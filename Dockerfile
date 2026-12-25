# Gateway-only image (no model, no torch). The engine runs in the separate vLLM container.
FROM python:3.12.12-slim
WORKDIR /app
COPY requirements/fixture.txt requirements/gateway.txt requirements/
RUN pip install --no-cache-dir -r requirements/gateway.txt
COPY src ./src
ENV PYTHONPATH=/app/src
USER 65534
EXPOSE 8080
ENTRYPOINT ["python", "-m", "inference_bench.cli"]
# Listens on all container interfaces; publish the port on 127.0.0.1 only.
CMD ["serve", "--engine", "fixture", "--host", "0.0.0.0"]
