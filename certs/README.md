# Dodatni sertifikati

## `sectigo-dv-r36.pem`

Međusertifikat **Sectigo Public Server Authentication CA DV R36**
(izdavalac: Sectigo Public Server Authentication Root R46).

- SHA-256: `8C:54:C3:34:B6:6B:A4:E4:26:77:2A:F4:A3:F9:13:6C:19:A1:AE:C7:29:FD:B2:8C:53:5C:07:A5:A4:EF:22:E0`
- važi do: 21. 3. 2036.
- izvor: <http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt>
  (AIA adresa iz sertifikata sajta)

### Zašto

`slglasnik.com` i `propisi.pravno-informacioni-sistem.rs` šalju samo svoj
sertifikat, bez međusertifikata. Pregledači ga sami dopune, ali curl i Python
padaju sa `unable to get local issuer certificate`. Ovaj fajl je **dopuna**
sistemskim korenima. TLS provera ostaje uključena, a lanac se i dalje završava
na korenu iz sistemskog skladišta.

### Upotreba

curl, uz bundle napravljen od sistemskih korena i ovog fajla:

```sh
cat /etc/ssl/certs/ca-certificates.crt certs/sectigo-dv-r36.pem > /tmp/ca-plus.pem
curl --cacert /tmp/ca-plus.pem https://www.slglasnik.com/
```

Python (`ssl`/`urllib`):

```python
import ssl
ctx = ssl.create_default_context()          # sistemski koreni
ctx.load_verify_locations("certs/sectigo-dv-r36.pem")
```

`requests`: prosledi `verify=` putanju do spojenog bundle-a, kao kod curl-a.

U okruženju sa agent proksijem umesto sistemskog bundle-a koristi
`~/.ccr/ca-bundle.crt`.

Ako sajtovi poprave lanac ili promene CA, ovaj fajl postaje suvišan. Proveri sa
`openssl s_client -connect www.slglasnik.com:443 -showcerts`.
