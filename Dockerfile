# Use Python 3.12, slim version - small and fast
FROM python:3.12-slim

# Set the working folder inside the container
WORKDIR /app

# Copy requirements first, so Docker can cache this step
COPY requirements.txt .

# Install Flask and Waitress
RUN pip install --no-cache-dir -r requirements.txt

# Copy all the CareerKojo code into the container
COPY . .

# CareerKojo runs on port 8080
EXPOSE 8080

# Start the app with Python
CMD ["python", "app.py"]