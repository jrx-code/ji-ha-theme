# JI Design distribution

Keep the HACS theme in ji-ha-theme and the integration in ji-style.
Preserve existing profile IDs and selectors. Never edit generated files by hand.
Build JI Design with tools/build.py --sync into an isolated staging copy of
ji-style. Copy only locked custom_components/ files to ji-style and only
locked assets/ and themes/ files to ji-ha-theme. Copy the full generated
design-lock.json to both repositories and compare against the source release.
Run README checks for both and compare YAML byte for byte before releasing.
Test on isolated HA. Roll back using the complete previous package.
