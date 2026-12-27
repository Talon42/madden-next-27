# Installer checksums

These SHA-256 values identify the exact installer files built for each
listed release. Compare the version and filename before using a value.

| Version | File | SHA-256 |
| --- | --- | --- |
| 1.2.9.0-alpha | MaddenNext27_Installer.exe | `d4e344c40164cc03028ea8e9a2750d6ba5662c909faf3e550d82e5b59a3a7113` |

In PowerShell, open the folder containing the downloaded installer and run:

    Get-FileHash -Algorithm SHA256 .\MaddenNext27_Installer.exe

The Hash value should match the listed value (upper/lower case does not
matter). If it differs, do not run that copy; download it again from the
official repository. A checksum confirms file integrity, not malware
safety; scanning the downloaded installer is still recommended.
