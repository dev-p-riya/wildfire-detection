"# wildfire-detection"# Wildfire Detection from Satellite Data



A Django app that downloads NASA FIRMS (VIIRS) heat detections for the Uttarakhand region,

groups them into events, flags possible static heat sources, ranks them and shows them on a map.



\## Setup

1\. python -m venv .venv

2\. .venv\\Scripts\\activate

3\. pip install -r requirements.txt

4\. Create .env with DJANGO\_SECRET\_KEY and FIRMS\_MAP\_KEY

5\. python manage.py migrate

6\. python manage.py ingest\_firms

7\. python manage.py group\_events

8\. python manage.py runserver



\## Limitations

\- Detections are heat anomalies, not confirmed fires.

\- It cannot yet separate forest fires from farm or industrial heat reliably.

\- Grouping limits and priority weights are hand-chosen and not validated.

\- Cloud, smoke and satellite pass times mean some fires are missed.

