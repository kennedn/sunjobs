# Sunjobs

Run a daily kubernetes cronjob that creates and manages a sunrise kubernetes cronjob, a sunset kubernetes cronjob or both for the day by leveraging OpenWeatherMap's API.

For example, you can use this to make a RESTful call to turn a smart bulb on and off at sunset and sunrise.

# Prerequisites

A kubernetes environment such as microk8s with CronJob time zone support and permission to create and patch cronjobs in the default namespace.

# Usage

#### Clone this repository:

```bash
git clone https://github.com/kennedn/subjobs
cd sunjobs
```

#### Create a config/variables.py file:

```bash
mkdir config
vi config/variables.py
```

Variables in variables.py are as follows:

|Variables        |Description|
|-----------------|------------------------------------------------------------------|
|OPENWEATHERMAP_API_KEY| API key for OpenWeatherMaps|
|LATITUDE | Latitude to sample sunrise / sunset times at|
|LONGITUDE | Longitude to sample sunrise / sunset times at|
|TIMEZONE| Timezone to be applied to returned UTC timestamps|
|CONTAINER_IMAGE | Container image to use for sunrise / sunset commands|
|SUNRISE_COMMAND | Optional command to run at sunrise|
|SUNSET_COMMAND  | Optional command to run at sunset|
|SUNRISE_JOB_NAME | Optional sunrise cronjob name (default: `sunrise-job`)|
|SUNSET_JOB_NAME | Optional sunset cronjob name (default: `sunset-job`)|
|OFFSET_MINUTES | Minutes to offset each cron schedule by|

Omit a command or set it to `None` or `[]` to skip that job. Skipping or renaming a job leaves its previous cronjob running.

Example:

```python
!/usr/bin/env python3
# Your OpenWeatherMap API key
OPENWEATHERMAP_API_KEY = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# Define location
LATITUDE = 51.550
LONGITUDE = -0.110

# Define timezone
TIMEZONE = "Europe/London"

# Container commands
CONTAINER_IMAGE = "curlimages/curl"
SUNRISE_COMMAND = ["curl", "-X", "PUT", "https://cool.api/v1/meross/sad_light?code=toggle&value=0"]
SUNSET_COMMAND = ["curl", "-X", "PUT", "https://cool.api/v1/meross/sad_light?code=toggle&value=1"]

# Trigger offset
OFFSET_MINUTES = 10
```

#### Apply the cronjob and variables.py to the cluster
```bash
kubectl apply -k .
```

#### Optional: Manually trigger the job and ensure the configured cronjobs appear
```bash 
kubectl create job --from=cronjob/sunjobs test-sunjobs
```

```bash
kubectl logs jobs/test-sunjobs
```

output:
```bash
❯ kubectl logs jobs/test-sunjobs
2023-10-21 10:49:35,501 - INFO - Scheduled sunrise-job at 45 07 * * * (Europe/London)
2023-10-21 10:49:35,531 - INFO - Scheduled sunset-job at 49 17 * * * (Europe/London)
```

```bash
kubectl get cronjobs
```

output:
```bash
❯ kubectl get cronjobs
NAME                      SCHEDULE      SUSPEND   ACTIVE   LAST SCHEDULE   AGE
sunjobs                   0 0 * * *     False     0        12h             40h
sunrise-job               45 07 * * *   False     0        <none>          41h
sunset-job                49 17 * * *   False     0        <none>          17m
```






