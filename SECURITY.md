# Security

This is a deliberately **unauthenticated bench-only** build. Anyone able to reach the adapter's HTTP server can execute root shell commands and change settings. Never expose it to the Internet, shared/public Wi-Fi or an untrusted network. POST and MIME/length checks are not authentication. It is not intended for production or public in-vehicle deployment.

The build requires explicit acknowledgment and does not flash automatically. The repository contains original overlay source and a narrow contextual patch, not prebuilt vendor firmware, secrets or device dumps. Do not attach private logs or credentials to bug reports. If a privacy/security concern involves sensitive data, contact the repository owner privately rather than posting an exploit or the data publicly.

The native update format has MD5 and CRC integrity checks, not cryptographic signing or authenticated update provenance. Import only the known OEM release and locally-built updates you control.
