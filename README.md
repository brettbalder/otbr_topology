See dockerhub: https://hub.docker.com/repository/docker/bbalder/otbr_topology/general

If you wish to rebuild the image yourself, a good starting Dockerfile is
```
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y docker.io && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod -R a+r /app

EXPOSE 8887

CMD ["sh", "-c", "uvicorn otbr_topology_server:app --host 0.0.0.0 --port ${PORT}"]

```

This image includes otbr_topology_server.py and requirements.txt files.


For Home Assistant users:
1. Place the 'index.html' file in `/<config>/www/otbr-map/`
2. In `/<config>/www/`, run the command `wget https://d3js.org/d3.v7.min.js` to install a required file.
3. To embed the webpage in you Home Assistant UI, add a manual card with:
```
type: iframe
url: /local/otbr-map/index.html
aspect_ratio: 100%
allow_scripts: true
```

<img width="715" height="579" alt="image" src="https://github.com/user-attachments/assets/2e831d80-9d13-407a-a684-df0e49c336ae" />
