FROM python:3.12-slim
WORKDIR /app
COPY mcp/ /app/mcp/
COPY tools/ /app/tools/
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python3", "/app/mcp/jiwang_aao_mcp_server.py"]
