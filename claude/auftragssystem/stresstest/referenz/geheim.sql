CREATE TABLE kunde (id INTEGER PRIMARY KEY, name TEXT NOT NULL, ort TEXT NOT NULL);
CREATE TABLE artikel (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kategorie TEXT NOT NULL, preis REAL NOT NULL);
CREATE TABLE bestellung (id INTEGER PRIMARY KEY, kunde_id INTEGER NOT NULL REFERENCES kunde(id), datum TEXT NOT NULL);
CREATE TABLE position (bestellung_id INTEGER NOT NULL REFERENCES bestellung(id), artikel_id INTEGER NOT NULL REFERENCES artikel(id), menge INTEGER NOT NULL, PRIMARY KEY (bestellung_id, artikel_id));
INSERT INTO kunde VALUES (1,'Zahn','Kempten'),(2,'Auer','Kempten'),(3,'Beck','Lindau'),(4,'Conz','Lindau'),(5,'Dorn','Lindau'),(6,'Auer','Memmingen');
INSERT INTO artikel VALUES (1,'Stift','Büro',2),(2,'Stuhl','Möbel',150),(3,'Lampe','Möbel',50),(4,'Papier','Büro',10),(5,'Server','IT',900),(6,'Tinte','Büro',25);
INSERT INTO bestellung VALUES (1,1,'2026-01-01'),(2,2,'2026-01-02'),(3,3,'2026-01-03'),(4,4,'2026-01-04'),(5,1,'2026-02-01'),(6,5,'2026-02-02');
INSERT INTO position VALUES (1,2,1),(2,3,3),(3,5,1),(4,2,6),(5,4,1),(5,1,5),(6,6,2);
