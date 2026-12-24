FROM python:3.12-slim

WORKDIR /app

# Πρώτα τα dependencies για καλύτερο Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Αντιγραφή του κώδικα
COPY src/ ./src/

# Προεπιλεγμένη εντολή εκτέλεσης
CMD ["python", "src/run_all.py"]
