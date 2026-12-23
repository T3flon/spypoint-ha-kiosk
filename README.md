# SpyPoint Photos for Home Assistant

See the latest photos of your SpyPoint cellular trail camera in Home
Assistant, and get a push notification with the picture whenever a new one
arrives. **All you need is your SpyPoint email and password.**

![Dashboard screenshot](docs/dashboard-screenshot-blurred.png)

The [Spypoint integration](https://github.com/happydev-ca/spypoint-home-assistant)
in HACS shows **sensors** (battery, signal, status) but not the photos. This
integration adds the **photos**. The two work side by side.

## Installation

You need [HACS](https://hacs.xyz/) and Home Assistant 2025.8 or newer.

1. **Download.** Click the button, then **Download**, and restart Home
   Assistant.

   [![Open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=T3flon&repository=spypoint-ha-kiosk&category=integration)

2. **Sign in.** Click the button and enter the email and password you use in
   the SpyPoint app.

   [![Add the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=spypoint_photos)

That's it. Each camera appears as a device with its latest 7 photos.

<details>
<summary>The buttons don't work?</summary>

- In HACS, open the three-dot menu → **Custom repositories**, add
  `https://github.com/T3flon/spypoint-ha-kiosk` with the type **Integration**,
  then search for *SpyPoint Photos* and download it. Restart Home Assistant.
- Go to **Settings → Devices & services → Add integration** and search for
  *SpyPoint Photos*.
- Without HACS: copy the folder `custom_components/spypoint_photos` into the
  `custom_components` folder of your Home Assistant configuration and restart.

</details>

## Put the photos on a dashboard

Open **Settings → Devices & services → SpyPoint Photos**, select your camera
and choose **Add to dashboard**.

For the layout in the screenshot (one large photo, smaller ones below), copy
[`examples/dashboard-photos.yaml`](examples/dashboard-photos.yaml).

## Push notification for new photos

You need the Home Assistant app on your phone.

[![Import the blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FT3flon%2Fspypoint-ha-kiosk%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fspypoint_photos%2Fnew_photo.yaml)

Import the blueprint, choose **Create automation**, then select the *Latest
photo* of your camera and your phone. No YAML needed.

## Settings

**Settings → Devices & services → SpyPoint Photos → Configure**:

| Setting | Default | Range |
|---|---|---|
| Number of photos per camera | 7 | 1–20 |
| Look for new photos every | 30 minutes | 10–1440 minutes |

## Good to know

- Photos can only appear after your camera has sent them to SpyPoint. How often
  it does that is set in the SpyPoint app.
- The integration keeps only the latest photos, and only in memory. It does not
  build an archive on disk.
- If several photos arrive at once, you get one notification with the newest.
  Photos that arrive while Home Assistant is off don't trigger one.
- Cameras that other people share with you are not supported.
- Your password is stored in Home Assistant and sent only to SpyPoint.
- SpyPoint has no official public API. If SpyPoint changes something, the
  integration may stop working until it is updated.

## Person and vehicle detection and photo archive

The original setup of this project, a script that runs outside Home Assistant,
is still available. It can alert you only when a **person** or a **vehicle** is on the photo and
keeps every photo as a file. It takes considerably more work to set up:
[manual setup](docs/manual-setup.md).

If you already use it, nothing changes for you. You can also run both.

## Development

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-test.txt
pytest
```

## Credits

The API was worked out with the help of [`pyspypoint`](https://github.com/hstern/pyspypoint), an
unofficial Python client for the SpyPoint cloud API, which the manual setup uses directly.
This project is not affiliated with SpyPoint.

## License

MIT — see [LICENSE](LICENSE).
