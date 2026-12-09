# Company WiFi and Network Troubleshooting Guide (approved)

Rules for all sections: never ask the employee for a password, PIN or verification code.
Steps are listed in the order they should be tried.

## [CONNECT] Unable to connect to Company-Secure WiFi
Symptoms: cannot connect, can't connect to Company-Secure, Company-Secure not showing in the network list, WiFi will not join, stuck on connecting, no WiFi, network not found, device will not join the WiFi.
Escalate if: all steps fail, Company-Secure is missing for other people in the same area, or the device is new and not yet enrolled.

1. **CONNECT-01**: Check that WiFi is turned on and that Airplane Mode is off. Turn WiFi off, wait 10 seconds, then turn it back on.
2. **CONNECT-02**: Check whether Company-Secure appears in the list of available networks. If it does not, move to an open area or closer to where you normally work and check again. Note where you were.
3. **CONNECT-03**: Make sure your device's date and time are set to update automatically, then try to join Company-Secure again.
4. **CONNECT-04**: Forget (remove) Company-Secure from your saved networks, then select it again and join using the sign-in method IT normally requires. Do not share your password or any codes in this chat.
5. **CONNECT-05**: Fully restart your device (not just sleep), wait for it to finish starting, then try to join Company-Secure again.
6. **CONNECT-06**: Check whether another device, such as your phone, can see and join Company-Secure from the same spot, and tell me the result.

## [NOINTERNET] Connected to WiFi but unable to access the internet
Symptoms: connected to WiFi but no internet, websites will not load, no internet access icon, limited connectivity, apps cannot connect, pages time out, connected but nothing loads.
Escalate if: all steps fail, or other people on the same network also have no internet.

1. **NOINTERNET-01**: Test whether the problem affects everything or just one site or app. Try opening two or three different websites or apps and tell me what happens.
2. **NOINTERNET-02**: If you are using a VPN, disconnect it and test again.
3. **NOINTERNET-03**: Turn WiFi off, wait 10 seconds, turn it back on, and wait for it to reconnect to Company-Secure.
4. **NOINTERNET-04**: Open a new browser window and try to visit any website. If a sign-in or terms page appears, complete it as normal.
5. **NOINTERNET-05**: On Windows, open Command Prompt and run ipconfig /release and then ipconfig /renew. On a Mac, go to System Settings, Network, Wi-Fi, Details, TCP/IP, and click Renew DHCP Lease. On a phone or tablet, forget the network and join it again.
6. **NOINTERNET-06**: On Windows, open Command Prompt and run ipconfig /flushdns. On other devices, skip this step.
7. **NOINTERNET-07**: Fully restart your device and test again.

## [SLOW] Slow WiFi or frequently dropped connections
Symptoms: slow WiFi, slow internet, laggy, buffering, video calls freeze, connection keeps dropping, disconnects often, unstable connection, intermittent WiFi, slow downloads.
Escalate if: the slowness or drops happen in a specific area for several people, or all steps fail.

1. **SLOW-01**: Note whether it is slow in everything or just one app, such as video calls. Close apps and browser tabs that use the network, pause large downloads, uploads or cloud syncs, and test again.
2. **SLOW-02**: Move closer to where you normally get a strong signal, or away from obstructions, and tell me whether it improves in a different spot.
3. **SLOW-03**: If your device offers separate 2.4 GHz and 5 GHz options for the company network, choose 5 GHz. If only one is shown, skip this step.
4. **SLOW-04**: If you are using a VPN, disconnect it temporarily and test again.
5. **SLOW-05**: Turn WiFi off, wait 10 seconds, then turn it back on.
6. **SLOW-06**: Forget Company-Secure from your saved networks and join it again using the sign-in method IT normally requires. Do not share your password or any codes in this chat.
7. **SLOW-07**: Fully restart your device and test again.

## [AUTH] WiFi authentication errors
Symptoms: authentication failed, authentication error, incorrect username or password message, certificate warning, keeps asking me to sign in, login loop, 802.1X error, cannot verify identity, WiFi sign-in rejected.
Escalate if: the account is locked, a password reset is needed, or the certificate shown is not recognized. Account and password changes are handled by IT only.

1. **AUTH-01**: Read the error message carefully and tell me the exact wording.
2. **AUTH-02**: Check that your username is entered in the format IT requires, with no extra spaces and with Caps Lock off, and try signing in once more. Do not share your password in this chat.
3. **AUTH-03**: In a browser, check whether you can sign in to another company service, such as email, with the same account, and tell me the result.
4. **AUTH-04**: Make sure your device's date and time are set to update automatically, then try again.
5. **AUTH-05**: Forget Company-Secure and join it again. If a certificate prompt names your company's network, accept it. If it names something unfamiliar, do not accept it and tell me.
6. **AUTH-06**: Fully restart your device and try to sign in again.

## [OUT_OF_SCOPE] Issues that require IT technicians
Symptoms: forgot password, password reset, account locked, account disabled, account permissions, access rights, router, access point, switch, network equipment, hardware failure, firewall, VPN server configuration, new device enrollment, security incident, phishing.
Escalate immediately: these cannot be solved by employee self-service steps. There are no troubleshooting steps for this section.
