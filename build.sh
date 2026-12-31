# φτιάχνει το πακέτο: build.sh φάκελος
tar --sort=name --mtime="@$(date +%s)" --owner=0 --group=0 -czf katalogos.tgz -C "$1" server.js public
sha256sum katalogos.tgz | cut -d' ' -f1 > version
