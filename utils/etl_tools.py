
import os,requests
import pandas as pd
class ETLTools:

    def __init__(self):
        pass

    def extract_load(self,url:str,output_folder:str,format:str):
        # Implement the extract and load logic here
        """
        This tool extracts the data from the API(url) and loads it into the desired destination(output_folder).
        Args:
            url (str): The API endpoint to extract data from.
            output_folder (str): The folder where the extracted data will be loaded.
            format (str): The format in which to save the extracted data (e.g., 'json').

        Returns:
            str : A message indicating the success or failure of the operation

        """
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        output_path = os.path.join(project_root, output_folder)

        try:
            response=requests.get(url)
            response.raise_for_status()
            date = response.json()
            filename = os.path.join(output_path, f"extracted_data.{format}")
            os.makedirs(output_path, exist_ok=True)
            df = pd.json_normalize(date["results"])
            if format == "json":
                df.to_json(filename, orient="records", lines=True)
            elif format == "csv":
                df.to_csv(filename, index=False)
            elif format == "parquet":
                df.to_parquet(filename, index=False)
            else:
                return f"Unsupported format: {format}"

            return f"Data successfully loaded to {filename}"
        except requests.RequestException as e:
            return f"Failed to extract data from {url}: {e}"
        except Exception as e:
            return f"An error occurred: {e}"

    def transform_load_context(self,file_path:str, output_folder:str, output_format:str):
        """
        This tool transforms the data from the given file and loads it into the desired destination(output_folder).
        Args:
            file_path (str): The path to the file to transform.
            output_folder (str): The folder where the transformed data will be loaded.
            output_format (str): The format in which to save the transformed data (e.g., 'json').

        Returns:
            str : A message indicating the success or failure of the operation

        """
        file_extension = os.path.splitext(file_path)[1].lower()
        if file_extension == ".csv":
            df = pd.read_csv(file_path)
        elif file_extension == ".json":
            df = pd.read_json(file_path, lines=True)
        elif file_extension == ".parquet":
            df = pd.read_parquet(file_path)
        else:
            return f"Unsupported file extension: {file_extension}"

        top_3_rows = str(df.head(3))
        return top_3_rows 

    def execute_code(self,code:str):
        """
        This tool executes the given Python code.
        Args:
            code (str): The Python code to be executed.

        Returns:
            str : The output or error message resulting from the code execution.
        """
        try:
            exec(code)
            return "Code executed successfully."
        except Exception as e:
            return f"An error occurred during code execution: {e}"

        
if __name__ == "__main__":
    obj = ETLTools()
    #print(obj.extract_load("https://pokeapi.co/api/v2/pokemon/", "data/extract", "csv"))
    path = "C:\\servers\\DataAgent\\data\\extract\\extracted_data.csv"
    print(obj.transform_load_context(path, "C:\\servers\\DataAgent\\data\\transform", "csv"))