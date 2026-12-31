# φτιάχνει το πακέτο: build.sh φάκελος
tar --sort=name --mtime=2026-01-01 --owner=0 --group=0 -czf katalogos.tgz -C "$1" server.js public
sha256sum katalogos.tgz | cut -d' ' -f1 > version
