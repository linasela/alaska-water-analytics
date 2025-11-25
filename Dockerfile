# 1. Use Python 3.12
FROM python:3.12-slim

# 2. Set the folder inside the container
WORKDIR /app

# 3. Copy all your code
COPY . .

# 4. Install your Python libraries
# We upgrade pip first to ensure it can find the latest versions of your packages
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 5. Tell Cloud Run we are listening on port 8080
EXPOSE 8080

# 6. Run the app
CMD ["streamlit", "run", "main.py", "--server.port=8080", "--server.address=0.0.0.0"]