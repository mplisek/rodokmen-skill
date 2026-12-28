// Vydání webu pro stránku „Co je nového“ (../tools/vydani.py): „pred“ před sestavením ostrého webu, „stitek“ po nahrání.
// Štítek nasazení nikdy nezastaví (web už je venku); „pred“ ano – na neuložených datech.
import { python } from "./python.mjs";

const krok = process.argv[2];
const r = python("vydani.py", [krok]);
process.exit(krok === "stitek" ? 0 : r.status ?? 1);
