#!/bin/bash
# Στήσιμο καταλόγου. Γράφει τα αρχεία και η δουλειά γίνεται στην πρώτη εκκίνηση.
set -e
mkdir -p /usr/local/lib/katalogos /etc/katalogos
cat > /etc/katalogos/env <<E
PORT=8787
HOST=127.0.0.1
DATA_DIR=/var/lib/katalogos
TZ_SHOP=Asia/Nicosia
TRUST_PROXY=1
DEMO_PAY=1
OPEN_TABLES=1
ADMIN_PIN_HASH=$(cat /etc/katalogos/pin)
E
chmod 600 /etc/katalogos/env
echo 'v2202612493019589200.bestsrv.de menu.redmadness.gr' > /etc/katalogos/domains
cat > /usr/local/lib/katalogos/update <<'E'
#!/bin/bash
# Κατεβάζει νέα έκδοση, αν υπάρχει. Αν δεν ξεκινήσει, γυρίζει στην παλιά.
set -e
SRC=https://raw.githubusercontent.com/kotetsi/olympiakos-site/katalogos; D=${D:-/opt/katalogos}
v=$(curl -fsS --max-time 30 $SRC/version); [[ $v =~ ^[a-f0-9]{64}$ ]]
[ "$v" = "$(cat $D/.version 2>/dev/null)" ] || [ "$v" = "$(cat $D.bad 2>/dev/null)" ] && exit 0
T=$(mktemp -d); trap 'rm -rf $T' EXIT
curl -fsS --max-time 300 -o $T/k.tgz $SRC/katalogos.tgz
echo "$v  $T/k.tgz" | sha256sum -c --quiet
mkdir $T/n; tar xzf $T/k.tgz -C $T/n --no-same-owner --no-same-permissions; node --check $T/n/server.js
echo $v > $T/n/.version; chmod -R u=rwX,go=rX $T/n
rm -rf $D.old; [ -d $D ] && mv $D $D.old; mv $T/n $D
[ -n "$TEST" ] && exit 0
systemctl restart katalogos; sleep 4
if ! curl -fsS --max-time 5 -o /dev/null http://127.0.0.1:8787/api/hello && [ -d $D.old ]; then echo $v > $D.bad; rm -rf $D; mv $D.old $D; systemctl restart katalogos; exit 1; fi
E
cat > /usr/local/lib/katalogos/cert <<'E'
#!/bin/bash
# Πιστοποιητικό για κάθε διεύθυνση που δείχνει εδώ
ip=$(ip -4 route get 1.1.1.1 | grep -oP 'src \K\S+')
for d in $(cat /etc/katalogos/domains); do
  [ -d /etc/letsencrypt/live/$d ] && continue
  getent ahostsv4 $d | grep -q "^$ip " || continue
  certbot --nginx -n --agree-tos --register-unsafely-without-email --redirect -d $d || true
done
E
cat > /usr/local/lib/katalogos/setup <<'E'
#!/bin/bash
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends curl ca-certificates iproute2 nodejs nginx certbot python3-certbot-nginx unattended-upgrades
/usr/local/lib/katalogos/update
for d in $(cat /etc/katalogos/domains); do
f=/etc/nginx/sites-available/$d; [ -f $f ] || cat > $f <<N
server {
  listen 80; listen [::]:80; server_name $d; client_max_body_size 12m;
  location / { proxy_pass http://127.0.0.1:8787; proxy_http_version 1.1; proxy_buffering off; proxy_read_timeout 1h;
    proxy_set_header Host \$host; proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto \$scheme; }
}
N
ln -sf $f /etc/nginx/sites-enabled/$d; done
rm -f /etc/nginx/sites-enabled/default
nginx -t; systemctl enable nginx katalogos; systemctl restart nginx katalogos
systemctl enable --now katalogos-update.timer katalogos-cert.timer
touch /etc/katalogos/ready
E
chmod 755 /usr/local/lib/katalogos/*
U=/etc/systemd/system
cat > $U/katalogos.service <<'E'
[Unit]
Description=Ψηφιακός κατάλογος
After=network.target
[Service]
EnvironmentFile=/etc/katalogos/env
ExecStart=/usr/bin/node /opt/katalogos/server.js
DynamicUser=yes
StateDirectory=katalogos
StateDirectoryMode=0700
Restart=always
RestartSec=2
MemoryMax=400M
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
NoNewPrivileges=yes
[Install]
WantedBy=multi-user.target
E
cat > $U/katalogos-setup.service <<'E'
[Unit]
Description=Πρώτο στήσιμο καταλόγου
Wants=network-online.target
After=network-online.target
ConditionPathExists=!/etc/katalogos/ready
StartLimitIntervalSec=0
[Service]
Type=oneshot
ExecStart=/usr/local/lib/katalogos/setup
Restart=on-failure
RestartSec=30
[Install]
WantedBy=multi-user.target
E
for x in update:5 cert:15; do n=${x%:*}
printf '[Unit]\nDescription=Κατάλογος %s\n[Service]\nType=oneshot\nExecStart=/usr/local/lib/katalogos/%s\n' $n $n > $U/katalogos-$n.service
printf '[Unit]\nDescription=Κατάλογος %s\n[Timer]\nOnActiveSec=5\nOnUnitActiveSec=%smin\nOnUnitInactiveSec=%smin\n[Install]\nWantedBy=timers.target\n' $n ${x#*:} ${x#*:} > $U/katalogos-$n.timer
done
mkdir -p $U/multi-user.target.wants
ln -sf $U/katalogos-setup.service $U/multi-user.target.wants/katalogos-setup.service
