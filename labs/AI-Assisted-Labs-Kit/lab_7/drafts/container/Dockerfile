# SEEDED DRAFT for the review exercise: typical mistakes of an AI-generated Dockerfile. Never use it as is.
FROM python:latest
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt && pip install jupyter ipdb
ENV AP_API_KEY=ap-9d1c22e07b4f
EXPOSE 8010
CMD uvicorn ap_agent.api:app --host 0.0.0.0 --port 8010 --reload
