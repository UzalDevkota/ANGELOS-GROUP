import csv, io, os, re, secrets, sqlite3, time, uuid, zipfile
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, send_file, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parent
APP_ENV = os.environ.get('APP_ENV', 'development').strip().lower()
IS_PROD = APP_ENV == 'production'
FORCE_HTTPS = IS_PROD or os.environ.get('FORCE_HTTPS', '0') == '1'
TRUST_PROXY = max(0, int(os.environ.get('TRUST_PROXY', '1' if IS_PROD else '0')))

DATA = Path(os.environ.get('DATA_DIR', str(ROOT / 'data'))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
FILES = DATA / 'private_files'
FILES.mkdir(parents=True, exist_ok=True)
KEY = DATA / 'secret.key'

def load_secret_key():
    env_key = os.environ.get('SECRET_KEY', '').strip()
    if env_key:
        if IS_PROD and len(env_key) < 32:
            raise RuntimeError('SECRET_KEY must be at least 32 characters in production.')
        return env_key
    if IS_PROD:
        raise RuntimeError('SECRET_KEY environment variable is required when APP_ENV=production.')
    if not KEY.exists():
        KEY.write_text(secrets.token_hex(32), encoding='utf8')
        try:
            os.chmod(KEY, 0o600)
        except OSError:
            pass
    return KEY.read_text(encoding='utf8')

app = Flask(__name__)
app.secret_key = load_secret_key()
if TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=TRUST_PROXY, x_proto=TRUST_PROXY, x_host=TRUST_PROXY, x_port=TRUST_PROXY)

app.config.update(
    MAX_CONTENT_LENGTH=202 * 1024 * 1024,
    SESSION_COOKIE_NAME='__Host-angelos_session' if FORCE_HTTPS else 'angelos_session',
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=FORCE_HTTPS,
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)
MAX_UPLOAD_FILE = 50 * 1024 * 1024
MAX_UPLOAD_BATCH = 200 * 1024 * 1024
MAX_UPLOAD_FILES = 10
DB = DATA / 'recruitment.sqlite3'
STATUSES = ['Available', 'Pending', 'Selected', 'Hold']
STAGES = ['Doc Process', 'Doc Received', 'Visa Issued', 'Candidates Arrived']
CATEGORIES = ['Hospitality','Waiter / Waitress','Chef / Kitchen','Housekeeping','Bartender / Barista','Receptionist','Spa Therapist','Hairdresser','Sales','Warehouse','Construction','Electrician','Plumber','Factory','Agriculture','Domestic Worker','Driver','Security','Other']
UPLOAD_CATEGORIES = ['CV', 'Passport', 'Photograph', 'Certificate', 'Experience letter', 'Education', 'Introduction video', 'Other']
ALLOWED = {'pdf','doc','docx','jpg','jpeg','png','mp4','mov','webm'}
INLINE_PREVIEW_ALLOWED = {'pdf','jpg','jpeg','png','mp4','mov','webm'}
COMMON_WEAK_PASSWORDS = {'password123', 'password1234', '1234567890', 'qwerty12345', 'admin123456', 'angelos1234'}

def connect():
    if 'db' not in g:
        g.db = sqlite3.connect(DB, timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
        g.db.execute('PRAGMA busy_timeout=15000')
    return g.db

def query(sql, args=(), one=False):
    cur=connect().execute(sql,args)
    return cur.fetchone() if one else cur.fetchall()

def run(sql,args=()):
    return connect().execute(sql,args)

def now(): return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

def init():
    con=sqlite3.connect(DB, timeout=15)
    con.executescript('''
    PRAGMA foreign_keys=ON;
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL COLLATE NOCASE, password TEXT NOT NULL, role TEXT NOT NULL, name TEXT NOT NULL, phone TEXT DEFAULT '', active INTEGER DEFAULT 1, token_version INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS agencies(id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE REFERENCES users(id), company TEXT NOT NULL, country TEXT DEFAULT '', address TEXT DEFAULT '', approved INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE REFERENCES users(id), code TEXT UNIQUE, name TEXT NOT NULL, phone TEXT, email TEXT COLLATE NOCASE, nationality TEXT, position TEXT, experience INTEGER DEFAULT 0, location TEXT DEFAULT '', dob TEXT DEFAULT '', gender TEXT DEFAULT '', previous_company TEXT DEFAULT '', skills TEXT DEFAULT '', languages TEXT DEFAULT '', salary TEXT DEFAULT '', passport_number TEXT DEFAULT '', status TEXT DEFAULT 'Available', approved INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created TEXT NOT NULL);
    CREATE UNIQUE INDEX IF NOT EXISTS candidate_phone ON candidates(phone) WHERE phone IS NOT NULL AND phone != '';
    CREATE UNIQUE INDEX IF NOT EXISTS candidate_email ON candidates(email) WHERE email IS NOT NULL AND email != '';
    CREATE UNIQUE INDEX IF NOT EXISTS candidate_passport ON candidates(passport_number) WHERE passport_number IS NOT NULL AND passport_number != '';
    CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates(id), agency_id INTEGER NOT NULL REFERENCES agencies(id), selected_at TEXT, stage TEXT DEFAULT 'Doc Process', stage_updated TEXT, UNIQUE(candidate_id,agency_id));
    CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates(id), uploader_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL, stored TEXT NOT NULL, category TEXT NOT NULL, agency_access INTEGER DEFAULT 1, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates(id), agency_id INTEGER REFERENCES agencies(id), actor_id INTEGER REFERENCES users(id), kind TEXT NOT NULL, detail TEXT NOT NULL, remarks TEXT DEFAULT '', created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS interviews(id INTEGER PRIMARY KEY, candidate_id INTEGER REFERENCES candidates(id), agency_id INTEGER REFERENCES agencies(id), actor_id INTEGER REFERENCES users(id), date TEXT, result TEXT, remarks TEXT, completed INTEGER DEFAULT 0, created TEXT);
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), text TEXT NOT NULL, created TEXT NOT NULL, seen INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, sender_id INTEGER REFERENCES users(id), recipient_id INTEGER REFERENCES users(id), body TEXT NOT NULL, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT, message TEXT NOT NULL, created TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rate_limits(key TEXT PRIMARY KEY, count INTEGER NOT NULL, reset_at INTEGER NOT NULL);
    ''')
    cols={r[1] for r in con.execute('PRAGMA table_info(users)').fetchall()}
    if 'token_version' not in cols:
        con.execute('ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 1')
    if not con.execute('SELECT 1 FROM users LIMIT 1').fetchone():
        t=now()
        admin_email=os.environ.get('ADMIN_EMAIL','').strip().lower()
        admin_pw=os.environ.get('ADMIN_PASSWORD','')
        admin_name=os.environ.get('ADMIN_NAME','Platform Administrator').strip()[:120] or 'Platform Administrator'
        if admin_email and admin_pw:
            if not valid_password(admin_pw):
                raise RuntimeError('ADMIN_PASSWORD does not meet password strength requirements.')
            con.execute('INSERT INTO users(email,name,role,password,phone,created) VALUES(?,?,?,?,?,?)',(admin_email,admin_name,'admin',generate_password_hash(admin_pw),'',t))
        elif not IS_PROD and os.environ.get('SEED_DEMO','1')=='1':
            users=[('admin@demo.local','Admin Demo','admin','Admin@12345','+000 000 0001'),('agency@demo.local','Maya Brooks','agency','Agency@12345','+000 000 0002'),('candidate@demo.local','Amara Silva','candidate','Candidate@12345','+000 000 0003'),('agency2@demo.local','Owen Reed','agency','Agency@12345','+000 000 0004')]
            for email,name,role,pw,phone in users: con.execute('INSERT INTO users(email,name,role,password,phone,created) VALUES(?,?,?,?,?,?)',(email,name,role,generate_password_hash(pw),phone,t))
            con.execute("INSERT INTO agencies(user_id,company,country,address,approved) VALUES(2,'Summit Overseas','UAE','Demo address',1)")
            con.execute("INSERT INTO agencies(user_id,company,country,address,approved) VALUES(4,'Harbor Talent','Qatar','Demo address',1)")
            rows=[(3,'Amara Silva','+000 000 0003','candidate@demo.local','Nepal','Hospitality',5,'Dubai','English, Nepali','Customer service, guest relations','Available'),(None,'Noah Reyes','+000 000 0011','noah@example.test','Philippines','Chef / Kitchen',7,'Manila','English, Filipino','Kitchen management, food safety','Pending'),(None,'Lina Das','+000 000 0012','lina@example.test','India','Housekeeping',4,'Mumbai','English, Hindi','Room care, inventory','Selected'),(None,'Elias Khan','+000 000 0013','elias@example.test','Pakistan','Electrician',6,'Lahore','English, Urdu','Wiring, safety inspection','Hold'),(None,'Sofia Cruz','+000 000 0014','sofia@example.test','Philippines','Warehouse',3,'Cebu','English, Filipino','Stock control, logistics','Available')]
            for uid,name,phone,email,nation,position,exp,loc,languages,skills,status in rows:
                cur=con.execute('INSERT INTO candidates(user_id,name,phone,email,nationality,position,experience,location,languages,skills,status,approved,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,1,?)',(uid,name,phone,email,nation,position,exp,loc,languages,skills,status,t))
                cid=cur.lastrowid
                con.execute('UPDATE candidates SET code=? WHERE id=?',(f'CAN-{cid:05d}',cid))
                con.execute('INSERT INTO assignments(candidate_id,agency_id,selected_at) VALUES(?,?,?)',(cid,1,t if status=='Selected' else None))
            con.execute('INSERT INTO assignments(candidate_id,agency_id) VALUES(1,2)')
        else:
            app.logger.warning('Production database initialized with no users. Set ADMIN_EMAIL and ADMIN_PASSWORD to bootstrap an admin account.')
        con.commit()
    con.close()

def valid_password(p):
    if not p or len(p)<10 or len(p)>128: return False
    if p.lower() in COMMON_WEAK_PASSWORDS: return False
    classes=sum([any(c.islower() for c in p), any(c.isupper() for c in p), any(c.isdigit() for c in p), any(not c.isalnum() for c in p)])
    return classes>=3 or (len(p)>=14 and classes>=2)

init()

@app.errorhandler(400)
def bad_request(error):
    return (error.description if not IS_PROD and getattr(error,'description',None) else 'Invalid request.'), 400

@app.errorhandler(403)
def forbidden(error):
    return 'Access denied.', 403

@app.errorhandler(404)
def not_found(error):
    return 'Not found.', 404

@app.errorhandler(413)
def too_large(error):
    return 'Upload too large: each file must be 50 MB or less, and a batch must be 200 MB or less.', 413

@app.errorhandler(429)
def too_many(error):
    return 'Too many requests. Please wait a few minutes and try again.', 429

@app.errorhandler(500)
def server_error(error):
    return 'An internal server error occurred.', 500

def client_ip():
    return (request.remote_addr or 'unknown')[:64]

def check_rate_limit(bucket, key, limit, window_sec=900):
    now_ts=int(time.time())
    full_key=f'{bucket}:{key}'
    db=connect()
    db.execute('BEGIN IMMEDIATE')
    try:
        db.execute('DELETE FROM rate_limits WHERE reset_at<=?',(now_ts,))
        row=db.execute('SELECT count, reset_at FROM rate_limits WHERE key=?',(full_key,)).fetchone()
        if not row or row['reset_at']<=now_ts:
            db.execute('INSERT OR REPLACE INTO rate_limits(key,count,reset_at) VALUES(?,?,?)',(full_key,1,now_ts+window_sec))
            db.commit()
            return True, 0
        if row['count']>=limit:
            db.commit()
            return False, max(1, row['reset_at']-now_ts)
        db.execute('UPDATE rate_limits SET count=count+1 WHERE key=?',(full_key,))
        db.commit()
        return True, 0
    except Exception:
        db.rollback()
        return True, 0

def clear_rate_limit(bucket, key):
    run('DELETE FROM rate_limits WHERE key=?',(f'{bucket}:{key}',))
    commit()

@app.get('/healthz')
def healthz():
    query('SELECT 1', one=True)
    return jsonify(status='ok'), 200

@app.before_request
def security():
    if request.method == 'POST':
        if not session.get('csrf') or not secrets.compare_digest(session['csrf'], request.form.get('_csrf','')): abort(400,'Invalid form token. Refresh the page and try again.')
    if 'uid' in session:
        g.user=query('SELECT * FROM users WHERE id=? AND active=1',(session['uid'],),True)
        if not g.user or g.user['token_version']!=session.get('tver',1):
            session.clear()
            g.user=None
    else: g.user=None
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)

@app.after_request
def headers(response):
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='same-origin'
    response.headers['Cache-Control']='no-store'
    response.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
    response.headers['Cross-Origin-Opener-Policy']='same-origin'
    if FORCE_HTTPS or request.is_secure:
        response.headers['Strict-Transport-Security']='max-age=31536000; includeSubDomains'
    if 'Content-Security-Policy' not in response.headers:
        response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self'; form-action 'self'; frame-ancestors 'none'"
    return response

@app.teardown_appcontext
def close_db(e):
    if 'db' in g: g.db.close()

@app.context_processor
def context():
    return dict(user=g.get('user'),csrf=session.get('csrf'),statuses=STATUSES,stages=STAGES,categories=CATEGORIES,is_production=IS_PROD)

def role(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapped(*a,**kw):
            if not g.user: return redirect(url_for('login',kind=roles[0] if roles else 'candidate'))
            if g.user['role'] not in roles: abort(403)
            if g.user['role']=='agency' and not query('SELECT id FROM agencies WHERE user_id=? AND approved=1',(g.user['id'],),True): abort(403,'Agency approval is pending.')
            return fn(*a,**kw)
        return wrapped
    return deco

def agency_id():
    row=query('SELECT id FROM agencies WHERE user_id=? AND approved=1',(g.user['id'],),True)
    return row['id'] if row else None

def can_view(cid):
    if not g.user: return False
    if g.user['role']=='admin': return True
    if g.user['role']=='candidate': return bool(query('SELECT id FROM candidates WHERE id=? AND user_id=?',(cid,g.user['id']),True))
    return bool(query('SELECT a.id FROM assignments a JOIN candidates c ON c.id=a.candidate_id WHERE a.candidate_id=? AND a.agency_id=? AND c.approved=1 AND c.active=1',(cid,agency_id()),True))

def notify(uid,text):
    if uid: run('INSERT INTO notifications(user_id,text,created) VALUES(?,?,?)',(uid,text,now()))

def notify_admin(text):
    for u in query("SELECT id FROM users WHERE role='admin' AND active=1"): notify(u['id'],text)

def notify_candidate(cid,text):
    c=query('SELECT user_id FROM candidates WHERE id=?',(cid,),True)
    if c: notify(c['user_id'],text)

def activity(cid,kind,detail,remarks='',aid=None):
    run('INSERT INTO activities(candidate_id,agency_id,actor_id,kind,detail,remarks,created) VALUES(?,?,?,?,?,?,?)',(cid,aid,g.user['id'],kind,detail,remarks[:1000],now()))

def commit(): connect().commit()
def back():
    ref=request.referrer
    if ref:
        target=urlsplit(ref)
        host=urlsplit(request.host_url)
        if target.scheme in ('http','https') and target.netloc==host.netloc:
            return redirect(ref)
    return redirect(url_for('dashboard'))

@app.route('/')
def home(): return render_template('public.html')

@app.post('/contact')
def contact():
    if request.form.get('website','').strip():
        flash('Your message has been saved.')
        return redirect(url_for('home')+'#contact')
    allowed, _ = check_rate_limit('contact', client_ip(), 5, 900)
    if not allowed:
        flash('Too many enquiries submitted. Please wait a few minutes before trying again.','error')
        return redirect(url_for('home')+'#contact')
    name=request.form.get('name','').strip()[:120]; email=request.form.get('email','').strip()[:180]; phone=request.form.get('phone','').strip()[:40]; message=request.form.get('message','').strip()[:4000]
    if not name or '@' not in email or not message: flash('Please provide your name, email and message.','error')
    else:
        run('INSERT INTO contacts(name,email,phone,message,created) VALUES(?,?,?,?,?)',(name,email,phone,message,now())); notify_admin('New website contact message from '+name+'.'); commit(); flash('Your message has been saved for the admin team.')
    return redirect(url_for('home')+'#contact')

@app.get('/enquiries')
@role('admin')
def enquiries():
    return render_template('enquiries.html',rows=query('SELECT * FROM contacts ORDER BY id DESC'))

@app.get('/documents')
@role('admin')
def documents():
    term=request.args.get('q','').strip()[:100]
    rows=query('SELECT d.*,c.name candidate,c.code FROM documents d JOIN candidates c ON c.id=d.candidate_id WHERE d.name LIKE ? OR c.name LIKE ? OR c.code LIKE ? ORDER BY d.id DESC',('%'+term+'%',)*3)
    return render_template('documents.html',rows=rows)

@app.get('/candidate/<int:cid>/cv')
@role('admin','candidate','agency')
def generated_cv(cid):
    if not can_view(cid): abort(403)
    c=query('SELECT * FROM candidates WHERE id=?',(cid,),True)
    return render_template('cv.html',c=c)

@app.route('/login/<kind>',methods=['GET','POST'])
def login(kind):
    if kind not in ('admin','candidate','agency'): abort(404)
    if request.method=='POST':
        email=request.form.get('email','').strip().lower()[:180]; pw=request.form.get('password','')
        ip=client_ip()
        ok_ip, _ = check_rate_limit('login_ip', ip, 20, 900)
        ok_acct, _ = check_rate_limit('login_acct', f'{ip}:{email}', 5, 900)
        if not ok_ip or not ok_acct:
            flash('Too many sign-in attempts. Please wait 15 minutes and try again.','error')
            return render_template('auth.html',kind=kind,mode='login'), 429
        u=query('SELECT * FROM users WHERE email=? AND role=? AND active=1',(email,kind),True)
        if u and check_password_hash(u['password'],pw):
            if kind=='agency' and not query('SELECT id FROM agencies WHERE user_id=? AND approved=1',(u['id'],),True):
                flash('Your agency account is awaiting admin approval.','error')
            else:
                clear_rate_limit('login_acct', f'{ip}:{email}')
                session.clear(); session['uid']=u['id']; session['tver']=u['token_version']; session['csrf']=secrets.token_urlsafe(32); session.permanent=True
                return redirect(url_for('dashboard'))
        else: flash('Invalid email or password.','error')
    return render_template('auth.html',kind=kind,mode='login')

@app.route('/register/<kind>',methods=['GET','POST'])
def register(kind):
    if kind not in ('candidate','agency'): abort(404)
    if request.method=='POST':
        allowed, _ = check_rate_limit('register', client_ip(), 5, 900)
        if not allowed:
            flash('Too many registration attempts. Please wait 15 minutes and try again.','error')
            return render_template('auth.html',kind=kind,mode='register'), 429
        name=request.form.get('name','').strip()[:120]; email=request.form.get('email','').strip().lower()[:180]; phone=request.form.get('phone','').strip()[:40]; pw=request.form.get('password',''); position=request.form.get('position','').strip()[:100]; nationality=request.form.get('nationality','').strip()[:80]
        if not all((name,email,phone,pw)) or '@' not in email or not valid_password(pw) or (kind=='candidate' and not all((position,nationality))): flash('Complete all required fields; password must be at least 10 characters with uppercase, lowercase, and a number or symbol.','error')
        else:
            try:
                cur=run('INSERT INTO users(email,password,role,name,phone,created) VALUES(?,?,?,?,?,?)',(email,generate_password_hash(pw),kind,name,phone,now())); uid=cur.lastrowid
                if kind=='candidate':
                    cur=run('INSERT INTO candidates(user_id,name,email,phone,nationality,position,created) VALUES(?,?,?,?,?,?,?)',(uid,name,email,phone,nationality,position,now())); cid=cur.lastrowid
                    run('UPDATE candidates SET code=? WHERE id=?',(f'CAN-{cid:05d}',cid)); notify_admin(f'New candidate {name} registered ({"CAN-%05d" % cid}).')
                else:
                    company=request.form.get('company','').strip()[:160]
                    if not company: raise ValueError('Company is required.')
                    run('INSERT INTO agencies(user_id,company,country,address) VALUES(?,?,?,?)',(uid,company,request.form.get('country','')[:80],request.form.get('address','')[:250])); notify_admin(f'New agency {company} requests access.')
                commit(); flash('Registration complete. ' + ('Your agency account requires approval before login.' if kind=='agency' else 'Please sign in.'))
                return redirect(url_for('login',kind=kind))
            except (sqlite3.IntegrityError,ValueError):
                connect().rollback(); flash('Email or phone already exists, or required details are missing.','error')
    return render_template('auth.html',kind=kind,mode='register')

@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/dashboard')
@role('admin','candidate','agency')
def dashboard():
    if g.user['role']=='candidate':
        c=query('SELECT * FROM candidates WHERE user_id=?',(g.user['id'],),True)
        return redirect(url_for('profile',cid=c['id'])) if c else abort(404)
    if g.user['role']=='agency': return redirect(url_for('candidates'))
    counts={s:query('SELECT count(*) n FROM candidates WHERE status=?',(s,),True)['n'] for s in STATUSES}
    stats={'Candidates':query('SELECT count(*) n FROM candidates',one=True)['n'],'Agencies':query('SELECT count(*) n FROM agencies',one=True)['n'],'Documents':query('SELECT count(*) n FROM documents',one=True)['n'],'Interviews':query('SELECT count(*) n FROM interviews',one=True)['n']}
    recent=query('SELECT * FROM candidates ORDER BY id DESC LIMIT 6')
    return render_template('dashboard.html',counts=counts,stats=stats,recent=recent)

@app.route('/candidates')
@role('admin','agency')
def candidates():
    term=request.args.get('q','').strip()[:100]; status=request.args.get('status',''); position=request.args.get('position','').strip()[:100]; nation=request.args.get('nationality','').strip()[:100]; exp=request.args.get('experience','').strip(); selected=request.args.get('selected')=='1'
    params=[]; sql='SELECT c.*, a.selected_at, a.stage FROM candidates c LEFT JOIN assignments a ON 1=0'
    if g.user['role']=='agency':
        sql='SELECT c.*, a.selected_at, a.stage FROM candidates c JOIN assignments a ON a.candidate_id=c.id WHERE a.agency_id=? AND c.approved=1 AND c.active=1'; params=[agency_id()]
    else: sql+=' WHERE 1=1'
    if term: sql+=' AND (c.name LIKE ? OR c.code LIKE ? OR c.phone LIKE ?)'; params += [f'%{term}%']*3
    if status in STATUSES: sql+=' AND c.status=?'; params.append(status)
    if position: sql+=' AND c.position LIKE ?'; params.append(f'%{position}%')
    if nation: sql+=' AND c.nationality LIKE ?'; params.append(f'%{nation}%')
    if exp.isdigit(): sql+=' AND c.experience>=?'; params.append(int(exp))
    if selected and g.user['role']=='agency': sql+=" AND c.status='Selected' AND a.selected_at IS NOT NULL"
    sort=request.args.get('sort','recent'); sql+= {'name':' ORDER BY c.name COLLATE NOCASE','experience':' ORDER BY c.experience DESC','recent':' ORDER BY c.id DESC'}.get(sort,' ORDER BY c.id DESC')
    return render_template('candidates.html',rows=query(sql,params),selected=selected)

@app.route('/candidate/new',methods=['GET','POST'])
@role('admin')
def new_candidate():
    if request.method=='POST':
        name=request.form.get('name','').strip()[:120]; phone=request.form.get('phone','').strip()[:40]; email=request.form.get('email','').strip().lower()[:180]; position=request.form.get('position','').strip()[:100]; nationality=request.form.get('nationality','').strip()[:80]
        if not all([name,phone,email,position,nationality]) or '@' not in email: flash('Complete all required fields.','error')
        else:
            try:
                cur=run('INSERT INTO candidates(name,phone,email,position,nationality,created) VALUES(?,?,?,?,?,?)',(name,phone,email,position,nationality,now())); cid=cur.lastrowid
                run('UPDATE candidates SET code=? WHERE id=?',(f'CAN-{cid:05d}',cid)); activity(cid,'Created','Candidate added by admin'); commit(); return redirect(url_for('profile',cid=cid))
            except sqlite3.IntegrityError: connect().rollback(); flash('That email or phone already belongs to a candidate.','error')
    return render_template('new_candidate.html')

@app.route('/candidate/<int:cid>',methods=['GET','POST'])
@role('admin','candidate','agency')
def profile(cid):
    if not can_view(cid): abort(403)
    c=query('SELECT * FROM candidates WHERE id=?',(cid,),True)
    if not c: abort(404)
    if request.method=='POST':
        if g.user['role']=='agency': abort(403)
        try:
            exp=int(request.form.get('experience','0') or 0)
            if exp<0 or exp>80: raise ValueError()
            vals=[request.form.get(k,'').strip()[:limit] for k,limit in [('name',120),('phone',40),('email',180),('nationality',80),('position',100),('location',120),('dob',20),('gender',40),('previous_company',120),('skills',1000),('languages',300),('salary',100),('passport_number',100)]]
            if not all([vals[0],vals[1],vals[2],vals[3],vals[4]]) or '@' not in vals[2]: raise ValueError()
            run('UPDATE candidates SET name=?,phone=?,email=?,nationality=?,position=?,location=?,dob=?,gender=?,previous_company=?,skills=?,languages=?,salary=?,passport_number=?,experience=? WHERE id=?',(*vals,exp,cid))
            if g.user['role']=='candidate': run('UPDATE candidates SET approved=0 WHERE id=?',(cid,)); notify_admin(f'{vals[0]} updated their profile; review required.')
            activity(cid,'Profile updated','Profile details changed'); commit(); flash('Profile saved.' + (' Admin review is required.' if g.user['role']=='candidate' else ''))
            return redirect(url_for('profile',cid=cid))
        except (ValueError,sqlite3.IntegrityError): connect().rollback(); flash('Check required fields, experience and duplicate email, phone or passport.','error')
    docs=query('SELECT * FROM documents WHERE candidate_id=?'+(' AND agency_access=1' if g.user['role']=='agency' else '')+' ORDER BY id DESC',(cid,))
    assignments=query('SELECT a.*, ag.company FROM assignments a JOIN agencies ag ON ag.id=a.agency_id WHERE a.candidate_id=?'+(' AND a.agency_id=?' if g.user['role']=='agency' else ''),(cid,agency_id()) if g.user['role']=='agency' else (cid,)) if g.user['role']!='candidate' else []
    agencies=query('SELECT a.*,u.name contact FROM agencies a JOIN users u ON u.id=a.user_id WHERE a.approved=1 AND u.active=1 ORDER BY company') if g.user['role']=='admin' else []
    events=query('SELECT x.*,u.name actor,ag.company FROM activities x LEFT JOIN users u ON u.id=x.actor_id LEFT JOIN agencies ag ON ag.id=x.agency_id WHERE x.candidate_id=?'+(' AND x.agency_id=?' if g.user['role']=='agency' else '')+(' AND 1=0' if g.user['role']=='candidate' else '')+' ORDER BY x.id DESC LIMIT 50',(cid,agency_id()) if g.user['role']=='agency' else (cid,))
    return render_template('profile.html',c=c,docs=docs,assignments=assignments,agencies=agencies,events=events)

@app.post('/candidate/<int:cid>/approve')
@role('admin')
def approve(cid):
    c=query('SELECT * FROM candidates WHERE id=?',(cid,),True)
    if not c: abort(404)
    value=1 if request.form.get('approved')=='1' else 0
    run('UPDATE candidates SET approved=? WHERE id=?',(value,cid)); activity(cid,'Approval','Profile '+('approved' if value else 'requires review'))
    if value: notify_candidate(cid,'Your candidate profile was approved.')
    commit(); return back()

@app.post('/candidate/<int:cid>/assign')
@role('admin')
def assign(cid):
    try: aid=int(request.form.get('agency_id','0'))
    except ValueError: abort(400)
    if not query('SELECT id FROM candidates WHERE id=?',(cid,),True) or not query('SELECT id FROM agencies WHERE id=? AND approved=1',(aid,),True): abort(404)
    try:
        run('INSERT INTO assignments(candidate_id,agency_id) VALUES(?,?)',(cid,aid)); activity(cid,'Assignment','Candidate assigned to agency',aid=aid)
        u=query('SELECT user_id FROM agencies WHERE id=?',(aid,),True); notify(u['user_id'],'A candidate has been assigned to your agency.'); commit(); flash('Candidate assigned.')
    except sqlite3.IntegrityError: connect().rollback(); flash('Candidate is already assigned to that agency.','error')
    return back()

@app.post('/candidate/<int:cid>/status')
@role('admin','agency')
def change_status(cid):
    if not can_view(cid): abort(403)
    status=request.form.get('status'); remarks=request.form.get('remarks','').strip()[:1000]
    if status not in STATUSES: abort(400)
    connect().execute('BEGIN IMMEDIATE')
    c=query('SELECT * FROM candidates WHERE id=?',(cid,),True)
    aid=agency_id() if g.user['role']=='agency' else None
    assignment=query('SELECT selected_at FROM assignments WHERE candidate_id=? AND agency_id=?',(cid,aid),True) if aid else None
    new_selection=bool(aid and status=='Selected' and assignment and not assignment['selected_at'])
    if status!=c['status'] or new_selection:
        if status!=c['status']:
            run('UPDATE candidates SET status=? WHERE id=?',(status,cid))
            if status!='Selected': run('UPDATE assignments SET selected_at=NULL WHERE candidate_id=?',(cid,))
            activity(cid,'Status',f'{c["status"]} → {status}',remarks,aid); notify_candidate(cid,f'Your recruitment status changed to {status}.')
        if new_selection:
            run('UPDATE assignments SET selected_at=? WHERE candidate_id=? AND agency_id=?',(now(),cid,aid))
            if c['status']==status: activity(cid,'Selection','Candidate selected by agency',remarks,aid)
        notify_admin(f'{c["name"]}: '+(f'{c["status"]} → {status}.' if status!=c['status'] else 'selected by an additional agency.')); commit()
    flash('Recruitment status saved.'); return back()

@app.post('/candidate/<int:cid>/stage')
@role('agency')
def stage(cid):
    if not can_view(cid): abort(403)
    stage=request.form.get('stage'); aid=agency_id()
    a=query('SELECT a.*,c.status,c.name FROM assignments a JOIN candidates c ON c.id=a.candidate_id WHERE a.candidate_id=? AND a.agency_id=?',(cid,aid),True)
    if stage not in STAGES or not a or a['status']!='Selected' or not a['selected_at']: abort(400)
    if a['stage']!=stage:
        run('UPDATE assignments SET stage=?,stage_updated=? WHERE id=?',(stage,now(),a['id'])); activity(cid,'Document stage',f'{a["stage"]} → {stage}',aid=aid); notify_admin(f'{a["name"]}: document stage updated to {stage}.'); commit()
    flash('Document stage saved.'); return back()

@app.post('/candidate/<int:cid>/interview')
@role('agency')
def interview(cid):
    if not can_view(cid): abort(403)
    date=request.form.get('date','').strip()[:40]; result=request.form.get('result','').strip()[:120]; remarks=request.form.get('remarks','').strip()[:1000]; completed=request.form.get('completed')=='1'
    if not date: flash('Enter an interview date.','error'); return back()
    run('INSERT INTO interviews(candidate_id,agency_id,actor_id,date,result,remarks,completed,created) VALUES(?,?,?,?,?,?,?,?)',(cid,agency_id(),g.user['id'],date,result,remarks,int(completed),now()))
    activity(cid,'Interview',('Completed' if completed else 'Scheduled')+f' · {date} · {result}',remarks,agency_id()); notify_admin('Interview '+('completed' if completed else 'scheduled')+f' for candidate {cid}.'); notify_candidate(cid,'An interview was '+('completed' if completed else 'scheduled')+f' for {date}.'); commit(); flash('Interview recorded.'); return back()

def valid_file_signature(path, ext):
    with path.open('rb') as fh:
        head = fh.read(32)
    if ext == 'pdf':
        return head.startswith(b'%PDF-')
    if ext == 'png':
        return head.startswith(b'\x89PNG\r\n\x1a\n')
    if ext in ('jpg', 'jpeg'):
        return head.startswith(b'\xff\xd8\xff')
    if ext == 'doc':
        return head.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
    if ext == 'docx':
        if not head.startswith(b'PK\x03\x04'):
            return False
        try:
            with zipfile.ZipFile(path) as zf:
                return 'word/document.xml' in zf.namelist()
        except zipfile.BadZipFile:
            return False
    if ext in ('mp4', 'mov'):
        return len(head) >= 12 and head[4:8] in (b'ftyp', b'moov', b'mdat', b'wide', b'free')
    if ext == 'webm':
        return head.startswith(b'\x1a\x45\xdf\xa3')
    return False

@app.post('/candidate/<int:cid>/upload')
@role('admin','candidate')
def upload(cid):
    if not can_view(cid): abort(403)
    files=request.files.getlist('file'); category=request.form.get('category','Other').strip()
    if category not in UPLOAD_CATEGORIES: abort(400)
    if not files or any(not f.filename for f in files): flash('Choose one or more files.','error'); return back()
    if len(files)>MAX_UPLOAD_FILES: flash('Choose no more than 10 files per upload.','error'); return back()
    prepared=[]
    for f in files:
        filename=secure_filename(f.filename); ext=filename.rsplit('.',1)[-1].lower() if '.' in filename else ''
        if not filename or ext not in ALLOWED:
            flash('Unsupported file type. No files were uploaded.','error'); return back()
        prepared.append((f,filename,ext))
    paths=[]; total=0; shared=request.form.get('agency_access')=='1'
    try:
        for f,filename,ext in prepared:
            stored=uuid.uuid4().hex+'.'+ext; path=FILES/stored; size=0
            with path.open('xb') as out:
                paths.append(path)
                while True:
                    chunk=f.stream.read(1024*1024)
                    if not chunk: break
                    size+=len(chunk); total+=len(chunk)
                    if size>MAX_UPLOAD_FILE or total>MAX_UPLOAD_BATCH: raise ValueError('Each file must be 50 MB or less and the batch must be 200 MB or less.')
                    out.write(chunk)
            if not size: raise ValueError('Empty files cannot be uploaded.')
            if not valid_file_signature(path, ext): raise ValueError(f'File contents do not match .{ext} format.')
            run('INSERT INTO documents(candidate_id,uploader_id,name,stored,category,agency_access,created) VALUES(?,?,?,?,?,?,?)',(cid,g.user['id'],filename,stored,category,int(shared),now()))
            activity(cid,'Document','File uploaded: '+filename)
        notify_admin(f'{len(prepared)} {category} file(s) uploaded for candidate {cid}.')
        if shared:
            for a in query('SELECT ag.user_id FROM assignments x JOIN agencies ag ON ag.id=x.agency_id WHERE x.candidate_id=?',(cid,)): notify(a['user_id'],'Shared candidate documents were updated.')
        commit(); flash('File uploaded to private storage.' if len(prepared)==1 else f'{len(prepared)} files uploaded to private storage.')
    except Exception as e:
        connect().rollback()
        for path in paths: path.unlink(missing_ok=True)
        flash((str(e) if isinstance(e,ValueError) else 'Files could not be saved.')+' No files were uploaded.','error')
    return back()

@app.get('/file/<int:docid>')
@role('admin','candidate','agency')
def file(docid):
    d=query('SELECT * FROM documents WHERE id=?',(docid,),True)
    if not d or not can_view(d['candidate_id']) or (g.user['role']=='agency' and not d['agency_access']): abort(404)
    path=FILES / d['stored']
    if not path.is_file(): abort(404)
    ext=d['stored'].rsplit('.',1)[-1].lower() if '.' in d['stored'] else ''
    as_attachment = request.args.get('download')=='1' or ext not in INLINE_PREVIEW_ALLOWED
    return send_file(path,as_attachment=as_attachment,download_name=d['name'],conditional=True)

@app.post('/file/<int:docid>/delete')
@role('admin','candidate')
def delete_file(docid):
    d=query('SELECT * FROM documents WHERE id=?',(docid,),True)
    if not d or not can_view(d['candidate_id']) or (g.user['role']=='candidate' and d['uploader_id']!=g.user['id']): abort(403)
    run('DELETE FROM documents WHERE id=?',(docid,)); activity(d['candidate_id'],'Document','File deleted: '+d['name']); commit(); (FILES/d['stored']).unlink(missing_ok=True); flash('File deleted.'); return back()

@app.route('/activity')
@role('admin','agency')
def activities():
    aid=agency_id() if g.user['role']=='agency' else None
    where=' WHERE x.agency_id=?' if aid else ''
    events=query('SELECT x.*,c.name,c.code,c.position,ag.company,u.name actor FROM activities x JOIN candidates c ON c.id=x.candidate_id LEFT JOIN agencies ag ON ag.id=x.agency_id LEFT JOIN users u ON u.id=x.actor_id'+where+' ORDER BY x.id DESC LIMIT 500',(aid,) if aid else ())
    sql='SELECT i.*,c.name,c.code,c.position,ag.company FROM interviews i JOIN candidates c ON c.id=i.candidate_id JOIN agencies ag ON ag.id=i.agency_id WHERE i.completed=1'+(' AND i.agency_id=?' if aid else '')+' ORDER BY i.id DESC'
    interviews=query(sql,(aid,) if aid else ())
    if aid: current=query("SELECT c.*, ag.company, (SELECT remarks FROM activities x WHERE x.candidate_id=c.id AND x.agency_id=a.agency_id AND x.kind='Status' ORDER BY x.id DESC LIMIT 1) remarks FROM candidates c JOIN assignments a ON a.candidate_id=c.id JOIN agencies ag ON ag.id=a.agency_id WHERE a.agency_id=? AND c.approved=1 AND c.active=1 AND c.status IN ('Hold','Pending')",(aid,))
    else: current=query("SELECT c.*,'' company,'' remarks FROM candidates c WHERE c.status IN ('Hold','Pending')")
    return render_template('activity.html',events=events,interviews=interviews,current=current)

@app.route('/agencies')
@role('admin')
def agencies():
    rows=query('SELECT a.*,u.name,u.email,u.phone,u.active FROM agencies a JOIN users u ON u.id=a.user_id ORDER BY a.id DESC')
    return render_template('agencies.html',rows=rows)

@app.post('/agency/<int:aid>/approve')
@role('admin')
def agency_approve(aid):
    a=query('SELECT * FROM agencies WHERE id=?',(aid,),True)
    if not a: abort(404)
    value=1 if request.form.get('approved')=='1' else 0
    run('UPDATE agencies SET approved=? WHERE id=?',(value,aid)); notify(a['user_id'],'Your agency access was '+('approved.' if value else 'disabled.')); commit(); return back()

@app.route('/messages',methods=['GET','POST'])
@role('admin','candidate','agency')
def messages():
    if g.user['role']=='admin':
        peers=query("SELECT id,name,email,role FROM users WHERE role!='admin' AND active=1 ORDER BY name")
        try: peer=int(request.values.get('peer','0'))
        except ValueError: abort(400)
        if peer and not any(p['id']==peer for p in peers): abort(404)
    else:
        admin=query("SELECT id,name,email,role FROM users WHERE role='admin' AND active=1 ORDER BY id LIMIT 1",one=True)
        peers=[admin] if admin else []; peer=admin['id'] if admin else 0
    if request.method=='POST':
        body=request.form.get('body','').strip()[:4000]
        if not peer or not body: flash('Select a recipient and enter a message.','error')
        else:
            run('INSERT INTO messages(sender_id,recipient_id,body,created) VALUES(?,?,?,?)',(g.user['id'],peer,body,now())); notify(peer,'You have a new message from '+g.user['name']+'.'); commit(); return redirect(url_for('messages',peer=peer) if g.user['role']=='admin' else url_for('messages'))
    rows=query('SELECT m.*,u.name sender FROM messages m JOIN users u ON u.id=m.sender_id WHERE (m.sender_id=? AND m.recipient_id=?) OR (m.sender_id=? AND m.recipient_id=?) ORDER BY m.id',(g.user['id'],peer,peer,g.user['id'])) if peer else []
    return render_template('messages.html',peers=peers,peer=peer,rows=rows)

@app.route('/notifications',methods=['GET','POST'])
@role('admin','candidate','agency')
def notifications():
    if request.method=='POST': run('UPDATE notifications SET seen=1 WHERE user_id=?',(g.user['id'],)); commit(); return redirect(url_for('notifications'))
    return render_template('notifications.html',rows=query('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 200',(g.user['id'],)))

@app.route('/password',methods=['GET','POST'])
@role('admin','candidate','agency')
def password():
    if request.method=='POST':
        old=request.form.get('old',''); new=request.form.get('new','')
        if not check_password_hash(g.user['password'],old) or not valid_password(new): flash('Check your current password and use at least 10 characters with uppercase, lowercase, and a number or symbol.','error')
        else:
            new_ver = g.user['token_version'] + 1
            run('UPDATE users SET password=?, token_version=? WHERE id=?',(generate_password_hash(new),new_ver,g.user['id']))
            commit()
            session['tver'] = new_ver
            session['csrf'] = secrets.token_urlsafe(32)
            flash('Password changed.')
            return redirect(url_for('dashboard'))
    return render_template('password.html')

@app.get('/export')
@role('admin','agency')
def export():
    if g.user['role']=='admin': rows=query('SELECT code,name,position,nationality,experience,status,created FROM candidates ORDER BY name')
    else: rows=query('SELECT c.code,c.name,c.position,c.nationality,c.experience,c.status,c.created FROM candidates c JOIN assignments a ON a.candidate_id=c.id WHERE a.agency_id=? AND c.approved=1 AND c.active=1 ORDER BY c.name',(agency_id(),))
    wb=Workbook(); ws=wb.active; ws.title='Candidates'; ws.append(['Candidate ID','Name','Position','Nationality','Experience','Status','Registered'])
    for row in rows:
        # prevent Excel formula execution from user-supplied data
        ws.append([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in row])
    stream=io.BytesIO(); wb.save(stream); stream.seek(0)
    return send_file(stream,as_attachment=True,download_name='candidates.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__=='__main__':
    from waitress import serve
    host = os.environ.get('HOST', '0.0.0.0' if IS_PROD else '127.0.0.1')
    port = int(os.environ.get('PORT', '8765'))
    threads = int(os.environ.get('THREADS', '8'))
    print(f'Angelos Group recruitment platform running at http://{host}:{port} ({APP_ENV})', flush=True)
    serve(app, host=host, port=port, threads=threads)
