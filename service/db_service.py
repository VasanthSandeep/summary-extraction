import mysql.connector
from mysql.connector import Error
import os

class DBService:
    def __init__(self):
        self.host = "localhost"
        self.user = "root"
        self.password = ""
        self.database = "tender_automation_with_ai"

    def get_connection(self):
        """Creates a database connection."""
        try:
            # First connect to MySQL server without database to ensure DB exists
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            
            if connection.is_connected():
                cursor = connection.cursor()
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
                # print(f"🗄️  Database '{self.database}' checked/created.")
                cursor.close()
                connection.close()
            
            # Now connect to the specific database
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            return connection
        except Error as e:
            print(f"❌ Error connecting to MySQL: {e}")
            return None

    def create_all_tables(self):
        """Creates all required tables if they don't exist."""
        connection = self.get_connection()
        if connection is None:
            return

        try:
            cursor = connection.cursor()
            
            # 1. Incidents Table
            create_incidents_query = """
            CREATE TABLE IF NOT EXISTS incidents (
                id INT AUTO_INCREMENT PRIMARY KEY,
                type VARCHAR(100),
                incident_id VARCHAR(50) UNIQUE,
                severity VARCHAR(50),
                reason TEXT,
                product_category VARCHAR(255),
                status VARCHAR(50),
                escalated_date VARCHAR(50),
                incident_date VARCHAR(50),
                raised_against VARCHAR(100),
                organisation_name VARCHAR(255),
                seller_organisation_name VARCHAR(255),
                product_id VARCHAR(50),
                incident_for VARCHAR(255),
                scn_sent_date VARCHAR(50),
                scn_end_date VARCHAR(50),
                last_modified_role VARCHAR(100),
                last_modified_date VARCHAR(50),
                maker_role VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(create_incidents_query)

            # 2. Summary Images Table
            create_summary_images_query = """
            CREATE TABLE IF NOT EXISTS summary_images (
                id INT AUTO_INCREMENT PRIMARY KEY,
                table_name VARCHAR(100),
                image_name VARCHAR(255),
                image_data LONGBLOB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(create_summary_images_query)

            # 3. Orders Charts Table
            create_orders_charts_query = """
            CREATE TABLE IF NOT EXISTS orders_charts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                chart_name VARCHAR(255),
                image_data LONGBLOB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(create_orders_charts_query)

            # 4. Order Statistics Table (Consolidated)
            create_order_statistics_query = """
            CREATE TABLE IF NOT EXISTS order_statistics (
                id INT AUTO_INCREMENT PRIMARY KEY,
                category VARCHAR(100),
                status VARCHAR(100),
                value VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(create_order_statistics_query)

            print("🗄️  All database tables checked/created.")
            connection.commit()
            
        except Error as e:
            print(f"❌ Error creating tables: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

    def clear_old_data(self):
        """Clears data from tables for a fresh run (optional)."""
        connection = self.get_connection()
        if connection is None:
            return

        try:
            cursor = connection.cursor()
            tables = ['summary_images', 'orders_charts', 'order_statistics']
            for table in tables:
                cursor.execute(f"TRUNCATE TABLE {table}")
            print("🧹 Old database data cleared.")
            connection.commit()
        except Error as e:
            print(f"❌ Error clearing old data: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

    def store_summary_images(self, directory):
        """Stores all images from the summary directory into the database."""
        connection = self.get_connection()
        if connection is None or not os.path.exists(directory):
            return

        try:
            cursor = connection.cursor()
            count = 0
            
            for filename in os.listdir(directory):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    file_path = os.path.join(directory, filename)
                    with open(file_path, 'rb') as file:
                        binary_data = file.read()
                    
                    # Determine table name from filename or use a default
                    # Assuming filename might look like "summary_section.png"
                    table_name = "Summary Overview"
                    
                    query = "INSERT INTO summary_images (table_name, image_name, image_data) VALUES (%s, %s, %s)"
                    cursor.execute(query, (table_name, filename, binary_data))
                    count += 1
            
            connection.commit()
            print(f"🗄️  Stored {count} summary images in DB.")
        except Error as e:
            print(f"❌ Error storing summary images: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

    def store_orders_charts(self, directory):
        """Stores all chart images from the orders charts directory."""
        connection = self.get_connection()
        if connection is None or not os.path.exists(directory):
            return

        try:
            cursor = connection.cursor()
            count = 0
            
            for filename in os.listdir(directory):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    file_path = os.path.join(directory, filename)
                    with open(file_path, 'rb') as file:
                        binary_data = file.read()
                    
                    query = "INSERT INTO orders_charts (chart_name, image_data) VALUES (%s, %s)"
                    cursor.execute(query, (filename, binary_data))
                    count += 1
            
            connection.commit()
            print(f"🗄️  Stored {count} orders charts in DB.")
        except Error as e:
            print(f"❌ Error storing orders charts: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

    def store_orders_payments_data(self, data):
        """Stores extracted JSON data into the order_statistics table."""
        connection = self.get_connection()
        if connection is None or not data:
            return

        try:
            cursor = connection.cursor()
            records_to_insert = []
            
            # 1. Store Total Order Value and Volume
            val_vol = data.get("total_order_value_and_volume", {})
            if val_vol:
                if val_vol.get("order_value"):
                    records_to_insert.append(("order_value", "Total Order Value", val_vol.get("order_value")))
                if val_vol.get("order_volume"):
                    records_to_insert.append(("order_volume", "Total Order Volume", val_vol.get("order_volume")))
            
            # 2. Store Order Statistics
            order_stats = data.get("order_statistics", [])
            for item in order_stats:
                records_to_insert.append(("order_status", item['status'], str(item['count'])))
            
            # 3. Store Payment Statistics
            payment_stats = data.get("payment_statistics", [])
            for item in payment_stats:
                records_to_insert.append(("payment_status", item['status'], str(item['count'])))
            
            # Insert all records
            if records_to_insert:
                query = "INSERT INTO order_statistics (category, status, value) VALUES (%s, %s, %s)"
                cursor.executemany(query, records_to_insert)
                connection.commit()
                print(f"🗄️  Stored {len(records_to_insert)} records in order_statistics table.")
            
        except Error as e:
            print(f"❌ Error storing orders/payments data: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

    def create_table(self):
        """Deprecated: Use create_all_tables instead. Kept for backward compatibility if needed."""
        self.create_all_tables()

    def insert_incidents(self, incidents, incident_type):
        """
        Inserts a list of incident dictionaries into the database.
        Skips duplicates based on (incident_id, type).
        """
        if not incidents:
            return

        connection = self.get_connection()
        if connection is None:
            return

        try:
            # Add type to each record for the query (normalized to lowercase)
            for incident in incidents:
                incident['Type'] = incident_type.lower()

            cursor = connection.cursor()
            
            insert_query = """
            INSERT INTO incidents (
                type, incident_id, severity, reason, product_category, status,
                escalated_date, incident_date, raised_against, organisation_name,
                seller_organisation_name, product_id, incident_for, scn_sent_date,
                scn_end_date, last_modified_role, last_modified_date, maker_role
            ) VALUES (
                %(Type)s, %(Incident_ID)s, %(Severity)s, %(Reason)s, %(Product_Category)s, %(Status)s,
                %(Escalated_Date)s, %(Incident_Date)s, %(Raised_Against)s, %(Organisation_Name)s,
                %(Seller_Organisation_Name)s, %(Product_ID)s, %(Incident_For)s, %(SCN_Sent_Date)s,
                %(SCN_End_Date)s, %(Last_Modified_Role)s, %(Last_Modified_Date)s, %(Maker_Role)s
            )
            ON DUPLICATE KEY UPDATE
                type = VALUES(type),
                severity = VALUES(severity),
                reason = VALUES(reason),
                product_category = VALUES(product_category),
                status = VALUES(status),
                escalated_date = VALUES(escalated_date),
                incident_date = VALUES(incident_date),
                raised_against = VALUES(raised_against),
                organisation_name = VALUES(organisation_name),
                seller_organisation_name = VALUES(seller_organisation_name),
                product_id = VALUES(product_id),
                incident_for = VALUES(incident_for),
                scn_sent_date = VALUES(scn_sent_date),
                scn_end_date = VALUES(scn_end_date),
                last_modified_role = VALUES(last_modified_role),
                last_modified_date = VALUES(last_modified_date),
                maker_role = VALUES(maker_role)
            """
            
            cursor.executemany(insert_query, incidents)
            connection.commit()
            
            inserted = cursor.rowcount
            total = len(incidents)
            
            print(f"🗄️  Inserted/Updated {inserted}/{total} incidents ({incident_type}) into MySQL")
            
        except Error as e:
            print(f"❌ Error inserting data: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
