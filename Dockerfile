FROM python:3.13

ENV PYTHONUNBUFFERED=1
ENV TZ="Europe/Oslo"

WORKDIR /advent

RUN pip install discord.py[voice] audioop-lts
RUN apt update && apt install -y ffmpeg libffi-dev libnacl-dev python3-dev libopus0

COPY . ./

CMD ["python", "main.py"]