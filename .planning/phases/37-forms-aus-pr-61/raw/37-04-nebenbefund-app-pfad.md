# Nebenbefund 37-04: der App-Pfad hängt am Installationsweg

Gehört in die `37-04-SUMMARY.md`, Abschnitt "Lehre", als Schärfung der
Opcache-Lehre aus `37-03-SUMMARY.md`. Hier festgehalten, weil die Messung noch
läuft und die SUMMARY erst danach geschrieben wird.

## Der Befund

Forms liegt auf den beiden Strecken an verschiedenen Orten:

- **NC 34 (37-03):** `/var/www/html/custom_apps/forms`. Nicht weil Nextcloud das
  so wählt, sondern weil 5.3.8 über den Store-Tarball kam und der Tarball von
  Hand dorthin gelegt wurde (`occ app:install` nimmt keine Version, siehe
  Abweichung 3 in `37-03-SUMMARY.md`).
- **NC 35 (37-04):** `/var/www/html/apps/forms`. Hier hat `occ app:install`
  installiert, und das legt nach `apps`.

Der Pfad ist also keine Eigenschaft der Nextcloud-Version, sondern eine Folge des
Installationswegs. Jeder Schritt, der Dateien im Container anfasst oder prüft,
muss ihn zur Laufzeit ermitteln.

## Warum das die Opcache-Probe trifft

Die Lehre aus 37-03 verlangt vor jeder Messung einen Beleg, dass der Versionsmix
vorbei ist. Eine Probe über das **Dateialter** an einem fest verdrahteten Pfad
leistet das auf NC 35 nicht: sie prüft eine Datei, die es dort nicht gibt, und
meldet `Alter 0`. Das ist nicht etwa ein Fehler, sondern ein stilles falsches OK.
Sie sieht aus wie "frisch ersetzt, alles in Ordnung", obwohl sie gar nichts
gemessen hat. Genau dieser Fehlschluss ist beim Lauf passiert.

**Aufgefangen hat es allein die 401-Probe:** unangemeldet muss die Route 401 mit
Inhalt liefern und nicht 200 mit 0 Bytes. Sie misst Verhalten statt Dateizustand
und ist deshalb vom Pfad unabhängig.

## Konsequenz für 37-04 und die Folgepläne

1. **Die 401-Probe ist die verbindliche Probe**, nicht die Dateialter-Probe. Die
   Dateialter-Probe darf höchstens Zusatzbeleg sein.
2. **Pfad nie verdrahten.** Er ist zur Laufzeit zu erfragen, der direkte Weg ist
   `occ app:getpath forms`. Nicht von mir gefahren, während die Messung läuft,
   deshalb als Weg benannt und nicht als Messung.
3. **Eine Probe, deren Gegenstand fehlt, muss fehlschlagen**, nicht mit `0`
   antworten. Fehlender Pfad heißt Abbruch mit Begründung, denn ein Nullwert ist
   hier nicht unterscheidbar von einem guten Ergebnis. Dieselbe Fehlerform wie der
   Hamburg-Befund vom 08.12. und wie der Versionsmix selbst: ein Erfolgsstatus,
   unter dem nichts steht.

## Was unberührt bleibt

`scripts/forms_measure.py` führt nur `FORMS_BASE = "/ocs/v2.php/apps/forms/api/v3"`,
und das ist eine HTTP-Route, kein Dateipfad. Weder die Opcache- noch die 401-Probe
stehen im Code oder in `37-04-PLAN.md`, beide sind Verfahrensschritte von Hand aus
der 37-03-Lehre. Der Befund braucht also keine Code-Änderung, sondern gehört in
die SUMMARY und in die Übergabe an 37-05 und folgende.
