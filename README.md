# Running the Application Locally on Docker

`docker build -t pa_question_extraction .`

`docker run -d -p 8000:8000 pa_question_extraction`

# Adding Python Libraries

`docker run -it --name pa_container pa_question_extraction bash` // `bash` allows starting of the container in the terminal
