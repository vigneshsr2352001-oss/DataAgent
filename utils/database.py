

import pymysql


class DatabaseUtil:
    def __init__(self, dbConfig):
        try:
            self.dbConfig = dbConfig
            self.connection = pymysql.connect(**dbConfig)
        except Exception as e:
            print(f"Error Connecting to DatabaseUtil: {e}")
            self.connection = None

    def schema_details(self, schema_name):
        # Schema name is agentDB
        # tables names are 5 in total
        # Column names for each table,
        # Demo Data/Dummy Data
        cursor = None
        schema_info_context = ""
        try:
            connection = self.connection
            if connection is None:
                raise ConnectionError("Database connection is not available.")

            cursor = connection.cursor()
            schema_info_context = f"Database Schema {schema_name}:\n "
            cursor.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s;",
                (schema_name,),
            )
            tables_list = cursor.fetchall()
            for table in tables_list:
                table_name = table[0]
                schema_info_context = f"{schema_info_context}Table: {table_name}\n"

                # Adding Columns & Data Types
                cursor.execute(
                    "SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = %s AND table_name = %s;",
                    (schema_name, table_name),
                )
                columns = cursor.fetchall()
                for column in columns:
                    column_name = column[0]
                    data_type = column[1]
                    schema_info_context = (
                        f"{schema_info_context}    Column: {column_name}, Data Type: {data_type}\n"
                    )
                cursor.execute(
                    "SELECT * FROM {schema_name}.{table_name} LIMIT 5;".format(
                        schema_name=schema_name, table_name=table_name
                    )
                )
                sample_data = cursor.fetchall()
                schema_info_context = f"{schema_info_context}    Sample Data: {sample_data}\n"
        except Exception as e:
            print(f"Error Retrieving Schema Details: {e}")
            schema_info_context = (
                f"Error occurred while retrieving schema details for {schema_name}\n"
            )
        finally:
            if cursor:
                cursor.close()
            if self.connection:
                self.connection.close()
            return schema_info_context

    def execute_sql(self, query):
        cursor = None
        try:
            connection = self.connection
            if connection is None:
                return "Database connection is not available."

            cursor = connection.cursor()
            cursor.execute(query)
            result = cursor.fetchall()
            return str(result)
        except Exception as e:
            print(f"Error Executing Query: {e}")
            return f"Error executing query: {e}"
        finally:
            if cursor:
                cursor.close()
            if self.connection:
                self.connection.close()


if __name__ == "__main__":
    obj = DatabaseUtil({
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "Vignesh23@",
        "database": "agentDB",
    })

    result = obj.schema_details("agentDB")
    with open("schema_details.txt", "w", encoding="utf-8") as file:
        file.write(result)

