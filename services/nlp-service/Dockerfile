# -------------------------------
# NLPs DOCKERFILE
# -------------------------------

FROM python:3.10-slim 

RUN apt-get update && apt-get install -y build-essential curl && rm -rf /var/lib/apt/lists/* 

WORKDIR /app 

COPY requirements.txt . 
RUN pip install --no-cache-dir -r requirements.txt 

# Download spaCy model at build time 
RUN python -m spacy download en_core_web_lg 

# Pre-download HuggingFace models into image cache
RUN python -c "\\
from transformers import pipeline: \\
pipeline(\'sentiment-analysis\', model=\'cardiffnlp/twitter-roberta-base-sentiment-latest\'); \\
pipeline(\'text-classification\', model=\'j-hartmann/emotion-english-distilroberta-base\', return_all_scores=True); \\
print(\'Models cached\')"

COPY . . 

EXPOSE 5001 

ENV FLASK_ENV=production
ENV DISABLE_KAFKA = false 

CMD ["gunicorn", "-w", "1" "--timeout", "180", "-b", "0.0.0.0:5001", "app:flask_app"]
