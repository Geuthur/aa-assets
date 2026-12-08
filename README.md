<div align="center">

# 🏗️ AA Assets

**Character and Corporation assets for [Alliance Auth](https://gitlab.com/allianceauth/allianceauth).**
Browse your assets by location and let members order items from corporation hangars.

[![Release](https://img.shields.io/github/v/release/Geuthur/aa-assets?label=release)](https://github.com/Geuthur/aa-assets/releases)
[![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13%20%7C%203.14-blue)](https://github.com/Geuthur/aa-assets/blob/master/pyproject.toml)
[![License](https://img.shields.io/github/license/geuthur/aa-assets)](LICENSE)
<br>
[![Tests](https://github.com/Geuthur/aa-assets/actions/workflows/autotester.yml/badge.svg)](https://github.com/Geuthur/aa-assets/actions/workflows/autotester.yml)
[![codecov](https://codecov.io/gh/Geuthur/aa-assets/graph/badge.svg?token=JumsRpUngc)](https://codecov.io/gh/Geuthur/aa-assets)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/Geuthur/aa-assets/master.svg)](https://results.pre-commit.ci/latest/github/Geuthur/aa-assets/master)
[![Translation status](https://weblate.geuthur.de/widget/allianceauth/aa-assets/svg-badge.svg)](https://weblate.geuthur.de/engage/allianceauth/)

[Features](#-features) · [Installation](#-installation) · [Permissions](#-permissions) · [Settings](#%EF%B8%8F-settings) · [Updating](#-updating) · [Translations](#-translations)

</div>

______________________________________________________________________

## ✨ Features

|     | Area              | What you get                                                                                                                    |
| :-: | :---------------- | :------------------------------------------------------------------------------------------------------------------------------ |
| 👤  | **Character**     | Assets of every added character, grouped by location and location flag                                                          |
| 🏢  | **Corporation**   | Assets of the corporation hangars (deliveries and divisions 1 to 7), added by a director                                        |
| 📍  | **Locations**     | All locations with assets on one page; stations, structures and the container a location sits in are resolved from ESI          |
| 🛒  | **Orders**        | Members order items from the assets they can see; managers complete, cancel or reopen the orders                                |
| 🔔  | **Notifications** | Alliance Auth notification and, if the user has a Discord account, a Discord message when an order is created or changes status |

**Everywhere**

- 🔄 Update status for every owner, section by section
- 🧭 Administration page for superusers: queue the asset, location and parent location updates or clear the cached ETags
- 🔕 Per-user setting to disable all notifications
- 🌍 Translated into several languages via Weblate

## 📦 Installation

> [!IMPORTANT]
> **Requirements:** Alliance Auth **5.5** or newer, Python 3.12 to 3.14.
> AA Assets uses [django-eveonline-sde](https://pypi.org/project/django-eveonline-sde/) for EVE static data; it is installed automatically.

### 1. Install the package

Activate the virtual environment of your Alliance Auth, then:

```shell
# AA Assets is not published on PyPI, install it from GitHub
pip install git+https://github.com/Geuthur/aa-assets.git
```

### 2. Add the apps to `local.py`

```python
INSTALLED_APPS += [
    "eve_sde",  # skip if already installed
    "assets",
]

# Required by eve_sde, skip if already present
INSTALLED_APPS = ["modeltranslation"] + INSTALLED_APPS
```

### 3. Add the scheduled tasks to `local.py`

```python
if "assets" in INSTALLED_APPS:
    CELERYBEAT_SCHEDULE["AA Assets :: Update All Assets"] = {
        "task": "assets.tasks.update_all_assets",
        "schedule": crontab(minute="*/15"),
    }
    CELERYBEAT_SCHEDULE["AA Assets :: Update All Locations"] = {
        "task": "assets.tasks.update_all_locations",
        "schedule": crontab(minute=0, hour="*/12"),
    }
    CELERYBEAT_SCHEDULE["AA Assets :: Update All Parent Locations"] = {
        "task": "assets.tasks.update_all_parent_locations",
        "schedule": crontab(minute=0, hour=0, day_of_week=0),
    }

# Skip if you already have it
if "eve_sde" in INSTALLED_APPS:
    CELERYBEAT_SCHEDULE["EVE SDE :: Check for SDE Updates"] = {
        "task": "eve_sde.tasks.check_for_sde_updates",
        "schedule": crontab(minute="0", hour="12"),  # daily 12:00 UTC
    }
```

### 4. Migrate, load the SDE and collect static files

```shell
python manage.py migrate eve_sde   # skip if already migrated
python manage.py migrate assets
python manage.py esde_load_sde   # once, skip if already loaded
python manage.py collectstatic --noinput
```

### 5. Restart Alliance Auth

Restart your supervisor services (or containers) so the workers pick up the new tasks.

### 6. Give permissions and add characters

Give your members `assets.basic_access` (see [Permissions](#-permissions)), then each user adds their characters with **Add Character** in the app menu. A director with `manage_corporation` adds the corporation with **Add Corporation**.

<details>
<summary><b>Optional: own log file</b></summary>

Make sure Alliance Auth can write to the `log` folder.

```python
LOGGING["handlers"]["assets_file"] = {
    "level": "INFO",
    "class": "logging.handlers.RotatingFileHandler",
    "filename": os.path.join(BASE_DIR, "log/assets.log"),
    "formatter": "verbose",
    "maxBytes": 1024 * 1024 * 5,
    "backupCount": 5,
}
LOGGING["loggers"]["extensions.assets"] = {
    "handlers": ["assets_file"],
    "level": "DEBUG",
}
```

</details>

## 🔐 Permissions

> [!IMPORTANT]
> `basic_access` is required to use the app. Users with a higher permission but without `basic_access` get no access to the API or the pages to add a corporation and to complete or reopen orders.

> [!NOTE]
> Superusers have the rights of `admin_access` and `manage_requests`.

| Permission           | Who should get it | Grants                                                            |
| :------------------- | :---------------- | :---------------------------------------------------------------- |
| `basic_access`       | All members       | Use the app, see their own characters and create orders           |
| `corporation_access` | Corp members      | See the assets of the corporation of their main character         |
| `admin_access`       | Admins            | See all assets and owners                                         |
| `manage_corporation` | Directors         | Add corporations (**Add Corporation**)                            |
| `manage_requests`    | Order managers    | See and manage all orders, get a notification for every new order |

## ⚙️ Settings

All settings are optional and go into `local.py`.

| Setting                       | Default                            | Description                                                                                                 |
| :---------------------------- | :--------------------------------- | :---------------------------------------------------------------------------------------------------------- |
| `ASSETS_APP_NAME`             | `"Assets"`                         | Name of the app in the menu                                                                                 |
| `ASSETS_TASKS_TIME_LIMIT`     | `600`                              | Time in seconds after which a task times out                                                                |
| `ASSETS_LOCATION_STALE_HOURS` | `168`                              | Hours after which an existing location (e.g. a structure) is updated again                                  |
| `ASSETS_UPDATE_PERIOD`        | `60`                               | Minutes after which the assets of an owner are fetched from ESI again (default of the `assets` entry below) |
| `ASSETS_STALE_TYPES`          | `{"assets": ASSETS_UPDATE_PERIOD}` | Minutes after which a section counts as stale, one entry per update section                                 |
| `ASSETS_CACHE_KEY`            | `"ASSETS"`                         | Cache key prefix of the ESI ETags that **Clear all cached ETags** removes                                   |
| `ASSETS_BULK_BATCH_SIZE`      | `500`                              | Database rows per batch                                                                                     |

## 🔄 Updating

```shell
pip install -U git+https://github.com/Geuthur/aa-assets.git
python manage.py migrate assets
python manage.py collectstatic --noinput
```

Then restart Alliance Auth. Check the [CHANGELOG](CHANGELOG.md) for breaking changes first.

## 🌍 Translations

[![Translations](https://weblate.geuthur.de/widget/allianceauth/aa-assets/multi-auto.svg)](https://weblate.geuthur.de/engage/allianceauth/)

Help translate AA Assets into your language on [Weblate](https://weblate.geuthur.de/engage/allianceauth/).

## 🤝 Contributing

Bug reports and ideas are welcome in the [issues](https://github.com/Geuthur/aa-assets/issues). Before a pull request, please read the [contribution guidelines](CONTRIBUTING.md).

If you like the app, you can support it here:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/W7W810Q5J4)
