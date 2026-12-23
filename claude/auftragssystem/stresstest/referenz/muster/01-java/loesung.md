# Lösung

## 1a
Siehe src/Geraet.java, Verleihbar.java, NichtVerfuegbarException.java.

## 1b
Siehe src/Bohrer.java und Kamera.java.

## 1c
Siehe src/Verleih.java.

## 2a
name() wird dynamisch gebunden, wert() statisch. i++/2 ist 3, danach ist i 8.

## 2b
hashCode fehlt, gleiche Punkte haben verschiedene Hashwerte und landen in verschiedenen Buckets.

## 2c
Nein, == vergleicht Referenzen, nur -128 bis 127 liegen im Cache. Richtig ist equals.

## 3a
Siehe src/Werkzeug.java.
