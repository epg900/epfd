FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# zipview needs the 7-Zip command line program (7z / 7zz).
# Opening .rar files also needs 7-Zip's RAR support (Debian: package "7zip-rar" / "p7zip-rar" from non-free).
#RUN apt-get update && apt-get install -y --no-install-recommends p7zip-full && rm -rf /var/lib/apt/lists/*

WORKDIR /epfa

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade -r requirements.txt

COPY . .
RUN chmod +x /epfa/7zz 
EXPOSE 80

# docker run -v $PWD/all_file:/epfa/all_file -p 80:80 epfa
CMD ["waitress-serve", "--listen=0.0.0.0:80", "--threads=8", "--max-request-body-size=10737418240", "--channel-timeout=600", "epfa.wsgi:application"]
