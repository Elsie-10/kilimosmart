
from sqlalchemy import text
from app.core.database import engine

def test_connection():
    try:
        with engine.connect() as connection:

            # Test PostgreSQL connection
            result = connection.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        current_schema()
                """)
            )

            print("Database connection successful!")
            print("Connection details:", result.fetchone())

            # Verify all seven tables
            tables = connection.execute(
                text("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
            )

            print("\nTables found:")
            for table in tables:
                print("-", table[0])

            # Verify extensions
            extensions = connection.execute(
                text("""
                    SELECT extname
                    FROM pg_extension
                    WHERE extname IN ('postgis', 'vector')
                    ORDER BY extname
                """)
            )

            print("\nExtensions:")
            for extension in extensions:
                print("-", extension[0])

    except Exception as error:
        print("Connection failed!")
        print("Error:", error)


if __name__ == "__main__":
    test_connection()
