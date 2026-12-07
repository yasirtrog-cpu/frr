FROM apify/actor-python:3.11
COPY requirements-apify.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY . ./
CMD ["python", "-m", "src.cloud_main"]
