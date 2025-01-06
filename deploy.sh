#!/bin/bash

git checkout -- deploy.sh
git pull origin main

if docker ps -a | grep -q 'pa_question_extraction'; then
    echo "Stopping and removing existing container..."
    docker stop pa_question_extraction
    docker rm -f pa_question_extraction
else 
    echo "No existing container found."
fi

echo lsof -i :8000

echo "Building container..."
docker build -t pa_question_extraction .
echo "Container built successfully."

echo "Starting a new container..."
docker run --name pa_question_extraction -d -p 8000:8000 pa_question_extraction