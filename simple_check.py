import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root', 
    password='',
    database='tender_automation_with_ai'
)

cursor = conn.cursor()

# Get total count
cursor.execute('SELECT COUNT(*) FROM incidents')
total = cursor.fetchone()[0]

print(f'\n{"="*50}')
print(f'Total incidents in database: {total}')
print(f'{"="*50}')

# Get counts by type
cursor.execute('SELECT type, COUNT(*) as cnt FROM incidents GROUP BY type ORDER BY cnt DESC')
results = cursor.fetchall()

print('\nBreakdown by type:')
for row in results:
    print(f'  {row[0]:20} {row[1]:>5}')

conn.close()
