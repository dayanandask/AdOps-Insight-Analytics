from sqlalchemy import create_engine
DATABASE_URL = "mysql+pymysql://root:sql1818@localhost:3306/ad_ops_dashboard"
try:
    engine = create_engine(DATABASE_URL)
    connection = engine.connect()
    print("Connection successful!")
    connection.close()
except Exception as e:
    print(f"Connection failed: {e}")
