Ensure you have Python 3.8 or higher

create python environment to install the dependecies
like:"python -m venv name of the environment"
"cd" to change the directory
"pip install fastapi uvicorn"

to start the server use
"uvicorn main:app --reload

success message:
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process  using WatchFiles
INFO:     Started server process 
INFO:     Waiting for application startup.
INFO:     Application startup complete.


to test the api you can use the URL :http://127.0.0.1:8000/docs
                                    &http://127.0.0.1:8000/redoc

for PostMan open it and and choose the json file from the body folder and paste
"{
  "title": "Buy Groceries",
  "status": "pending"
}"
click send and you will see 201 created


now to stop the server
"ctrl+c"