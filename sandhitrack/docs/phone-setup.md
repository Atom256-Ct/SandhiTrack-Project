# Use SandhiTrack on a phone

The phone opens the casebook in its browser or from its home screen. Keep the laptop running while you work. Both devices use the same fictional cases and practitioner accounts.

## Android or iPhone over trusted Wi-Fi

1. Connect the laptop and phone to the same trusted private network or personal hotspot. Find the laptop's IPv4 address under the active adapter in `ipconfig`.
2. In PowerShell, open the project folder and start the phone server. Replace the example address with the laptop’s current private address.

   ```powershell
   cd D:\techfest\sandhitrack
   python scripts/phone_demo.py --address 192.168.1.20
   ```

3. The command prints an HTTPS URL and the path to **SandhiTrack-demo.cer**. Transfer that public certificate from the laptop to your own demo phone using a trusted channel. Keep `server.key` on the laptop. The certificate identifies this laptop’s demo address. The signing key used to issue it is discarded during setup.
4. Trust the demo certificate on the phone. On **Android**, search Settings for *Install a certificate*, choose *CA certificate*, and select the transferred file. On **iPhone**, open the transferred certificate, install the downloaded profile in Settings, then enable it under *General → About → Certificate Trust Settings*. Remove the demo certificate from Settings after the event. [Apple certificate settings](https://support.apple.com/en-ie/102390)
5. Open the printed HTTPS URL and sign in. On **Android Chrome**, use the browser menu and choose *Add to Home screen* or *Install app*. On **iPhone Safari**, choose *Share → Add to Home Screen* and turn on *Open as Web App* if shown. [Apple home-screen apps](https://support.apple.com/guide/iphone/open-as-web-app-iphea86e5236/27/ios/27) · [Web app installation](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable)

The default phone port is 8743. If Windows requests network permission, select the trusted private network. Guest networks can block connections between devices. The same URL must load in the phone browser before home-screen installation will work. Changing the laptop IP requires starting the phone server with its new address and trusting that address’s certificate. Use Ctrl+C in its terminal to stop sharing.

## Android over USB

With Android platform-tools installed, connect your own USB-debugging-enabled phone and approve the laptop on the phone. Start the desktop preview on port 8740, then run:

```powershell
adb reverse tcp:8740 tcp:8740
```

Open **http://localhost:8740** in Chrome on that Android phone. This connection uses the cable. When finished, run `adb reverse --remove tcp:8740` and disable USB debugging.

## Design references

The four mobile tabs provide direct access to visit notes, follow-up, signed history and classical sources. The patient summary puts the selected case, affected knee and most recent reported pain above the visit form. The visual design uses an original book mark and botanical illustration. [NHS App navigation](https://design-system.nhsapp.service.nhs.uk/web/components/bottom-navigation/) · [OpenMRS patient chart](https://o3-docs.openmrs.org/en-US/docs/configure-o3/configure-the-patient-chart/)
