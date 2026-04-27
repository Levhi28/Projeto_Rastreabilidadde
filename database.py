import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'rastreabilidade.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS placas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            project TEXT,
            batch TEXT,
            material TEXT,
            station TEXT,
            jig TEXT,
            line TEXT,
            operator TEXT,
            test_time TEXT,
            duration_s INTEGER,
            result TEXT,
            fail_item TEXT,
            sn_board TEXT,
            btmac TEXT,
            rfid TEXT,
            total_steps INTEGER,
            passed_steps INTEGER,
            failed_steps INTEGER,
            steps_json TEXT,
            imported_at TEXT,
            UNIQUE(filename)
        )
    ''')
    conn.commit()
    conn.close()

def insert_placa(data):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR IGNORE INTO placas (
                filename, project, batch, material, station, jig, line,
                operator, test_time, duration_s, result, fail_item,
                sn_board, btmac, rfid, total_steps, passed_steps, failed_steps,
                steps_json, imported_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            data['filename'], data['project'], data['batch'], data['material'],
            data['station'], data['jig'], data['line'], data['operator'],
            data['test_time'], data['duration_s'], data['result'], data['fail_item'],
            data['sn_board'], data['btmac'], data['rfid'],
            data['total_steps'], data['passed_steps'], data['failed_steps'],
            json.dumps(data['steps']),
            __import__('datetime').datetime.now().isoformat()
        ))
        conn.commit()
        inserted = c.rowcount > 0
    except Exception as e:
        inserted = False
    finally:
        conn.close()
    return inserted

def get_all_placas():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM placas ORDER BY test_time DESC')
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def search_placa(sn):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT * FROM placas 
        WHERE sn_board LIKE ? OR filename LIKE ? OR btmac LIKE ?
        ORDER BY test_time DESC
    ''', (f'%{sn}%', f'%{sn}%', f'%{sn}%'))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN result='PASS' THEN 1 ELSE 0 END) as passed,
            SUM(CASE WHEN result='FAIL' THEN 1 ELSE 0 END) as failed,
            COUNT(DISTINCT jig) as total_jigs
        FROM placas
    ''')
    row = c.fetchone()
    
    # Yield por jig
    c.execute('''
        SELECT jig,
               COUNT(*) as total,
               SUM(CASE WHEN result='PASS' THEN 1 ELSE 0 END) as passed
        FROM placas
        GROUP BY jig
        ORDER BY total DESC
    ''')
    jigs = [{'jig': r[0], 'total': r[1], 'passed': r[2],
             'yield': round(r[2]/r[1]*100, 1) if r[1] else 0} for r in c.fetchall()]
    
    # Top falhas
    c.execute('''
        SELECT fail_item, COUNT(*) as cnt
        FROM placas
        WHERE result='FAIL' AND fail_item != ''
        GROUP BY fail_item
        ORDER BY cnt DESC
        LIMIT 10
    ''')
    top_fails = [{'item': r[0], 'count': r[1]} for r in c.fetchall()]
    
    conn.close()
    return {
        'total': row[0] or 0,
        'passed': row[1] or 0,
        'failed': row[2] or 0,
        'jigs': jigs,
        'top_fails': top_fails
    }

