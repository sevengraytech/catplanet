# Use a specific version instead of 'latest' for stability
FROM python:3.12-slim

WORKDIR /app

# Copy requirements first to leverage Docker caching
COPY requirements.txt /app/

# Upgrade pip and install dependencies
RUN pip install --no-cache-dir --upgrade pip &&  pip install --no-cache-dir -r requirements.txt

# Copy the rest of your application code
COPY . /app

# Corrected: Removed spaces around the '=' sign
ENV FLASK_ENV=development
# Note: Ensure KEY=VALUE does not contain real secrets here
ENV KEY=VALUE

# Double-check if port 500 is intentional (Flask default is 5000)
EXPOSE 500

CMD ["python", "app.py"]
