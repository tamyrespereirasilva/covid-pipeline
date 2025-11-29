FROM apache/spark:latest

USER root

# criar home válido pro usuário spark (importantíssimo!)
RUN mkdir -p /home/spark && chown -R spark:spark /home/spark
ENV HOME=/home/spark

# instalar python + dependências
RUN apt-get update && apt-get install -y python3 python3-pip && \
    pip3 install --upgrade pip && \
    pip3 install pyspark pandas pyarrow jupyterlab notebook && \
    rm -rf /var/lib/apt/lists/*

USER spark
WORKDIR /home/spark
