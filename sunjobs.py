import logging
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import requests
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
NAMESPACE = "default"
logger = logging.getLogger(__name__)


def configured_jobs(settings):
    jobs = {}
    for event in ("sunrise", "sunset"):
        key = event.upper()
        command = getattr(settings, f"{key}_COMMAND", None)
        if command is None or command == []:
            continue
        if not isinstance(command, list) or not all(
            isinstance(arg, str) for arg in command
        ):
            raise ValueError(f"{key}_COMMAND must be a list of strings")
        name = getattr(settings, f"{key}_JOB_NAME", None) or f"{event}-job"
        if name in jobs or name == "sunjobs":
            raise ValueError(f"CronJob name already in use: {name}")
        jobs[name] = (event, command)
    return jobs


def get_sun_times(settings):
    params = {
        "lat": settings.LATITUDE,
        "lon": settings.LONGITUDE,
        "appid": settings.OPENWEATHERMAP_API_KEY,
    }
    try:
        response = requests.get(WEATHER_URL, params=params, timeout=15)
        response.raise_for_status()
    except requests.RequestException as exc:
        # Request exceptions can include the API key in the URL.
        raise RuntimeError(
            f"OpenWeatherMap request failed ({type(exc).__name__})"
        ) from None
    return response.json()["sys"]


def upsert_cron_job(api, name, schedule, timezone, image, command):
    container = client.V1Container(name="curl-job", image=image, command=command)
    pod = client.V1PodSpec(containers=[container], restart_policy="OnFailure")
    job = client.V1JobSpec(template=client.V1PodTemplateSpec(spec=pod))
    cron_job = client.V1CronJob(
        metadata=client.V1ObjectMeta(name=name),
        spec=client.V1CronJobSpec(
            schedule=schedule,
            time_zone=timezone,
            job_template=client.V1JobTemplateSpec(spec=job),
        ),
    )
    try:
        api.patch_namespaced_cron_job(name=name, namespace=NAMESPACE, body=cron_job)
    except ApiException as exc:
        if exc.status != 404:
            raise
        api.create_namespaced_cron_job(namespace=NAMESPACE, body=cron_job)
    logger.info("Scheduled %s at %s (%s)", name, schedule, timezone)


def main():
    import variables as settings

    jobs = configured_jobs(settings)
    if not jobs:
        logger.info("No sunrise or sunset commands configured")
        return

    timezone = ZoneInfo(settings.TIMEZONE)
    offset = timedelta(minutes=settings.OFFSET_MINUTES)
    times = get_sun_times(settings)
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()

    api = client.BatchV1Api()
    for name, (event, command) in jobs.items():
        trigger = datetime.fromtimestamp(times[event], UTC) - offset
        schedule = trigger.astimezone(timezone).strftime("%M %H * * *")
        upsert_cron_job(
            api, name, schedule, settings.TIMEZONE, settings.CONTAINER_IMAGE, command
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )
    main()
