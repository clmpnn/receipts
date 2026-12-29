# The first stage installs the packages. The second one gets only the result.
FROM python:3.13-slim AS builder
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/packages -r requirements.txt

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=builder /packages /usr/local
WORKDIR /app
COPY main.py page.html preview.png ./
# Not as root, so a hole in the app is not a hole in the container
RUN useradd --system visitor
USER visitor
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
