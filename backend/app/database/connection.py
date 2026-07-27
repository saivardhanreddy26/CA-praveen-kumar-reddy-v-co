from app.database.session import engine


def check_connection():
    try:
        conn = engine.connect()
        conn.close()
        print("✅ Connected to Supabase successfully")
    except Exception as e:
        print("❌ Database connection failed")
        print(e)