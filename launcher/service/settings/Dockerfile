# The library service and nothing else. It holds no key and no game: both come from outside when it starts
FROM python:3.13-slim
RUN python -m pip install --no-cache-dir gunicorn==27.0.1
WORKDIR /app/service
COPY definition.py /app/
COPY service/library.py service/itch.py service/payments.py service/people.py service/service.py /app/service/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
# One worker: it counts how often somebody guesses a code, and two would each count for themselves
CMD ["gunicorn", "--bind", "0.0.0.0:8174", "--workers", "1", "--threads", "12", "--no-control-socket", "--worker-tmp-dir", "/tmp", "service:application()"]
