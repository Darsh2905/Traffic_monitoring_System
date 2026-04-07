import os
from roboflow import Roboflow
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get("ROBOFLOW_API_KEY")

if not api_key or api_key == "your_roboflow_key_here":
    print("API Key missing")
else:
    try:
        rf = Roboflow(api_key=api_key)
        # Fetching workspaces fails if we don't know the method, let's try get_workspace
        # or we just see if workpaces() property exists
        print("Your connected workspace permissions:")
        print(rf.workspace())
    except Exception as e:
        print(f"Error: {e}")
