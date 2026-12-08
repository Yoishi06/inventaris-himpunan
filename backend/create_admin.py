import bcrypt, pymysql

h = bcrypt.hashpw(b'admin123', bcrypt.gensalt(rounds=12)).decode()
print('HASH:', h)

conn = pymysql.connect(host='localhost', user='root', password='', database='inventory')
cur = conn.cursor()
cur.execute("SELECT id FROM users WHERE nim=%s", ('admin',))
row = cur.fetchone()
if row:
    print('Admin already exists, id=', row[0])
else:
    cur.execute(
        "INSERT INTO users (name, email, nim, role, status, password) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        ('Admin HMTI', 'admin@example.com', 'admin', 'admin', 'Aktif', h),
    )
    conn.commit()
    print('ADMIN CREATED')
cur.execute('SELECT id, nim, role, status FROM users WHERE nim=%s', ('admin',))
print(cur.fetchone())
conn.close()
