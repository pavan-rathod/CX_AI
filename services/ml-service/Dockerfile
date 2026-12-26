# ----------------------------------
# DOCKERFILE 
# ----------------------------------

FROM python:3.10-slim 
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/* 
WORKDIR /app 
COPY requirements.txt . 
RUN pip install --no-cache-dir -r requirements.txt 
COPY . . 
RUN mkdir -p saved_models 
EXPOSE 5002 
ENV FLASK_ENV=production
ENV DISABLE_KAFKA=false
CMD ["gunicorn", "-w", "1", "--timeout", "180", "-b", "0.0.0.0:5002", "app:flask_app"] 
