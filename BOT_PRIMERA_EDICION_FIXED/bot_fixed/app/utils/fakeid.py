"""
Generador de identidades falsas — CHK PIRATAS
Soporte por país: /fakeid [país]
Países: us, co, mx, br, ar, es, uk, ca, de, fr
"""
import random
from datetime import datetime, timedelta

EMAIL_DOMAINS  = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "protonmail.com", "icloud.com"]
CHROME_VERS    = list(range(110, 145))

# ── Datos por país ─────────────────────────────────────────────────────────────
_COUNTRIES: dict[str, dict] = {

    "us": {
        "name": "United States", "flag": "🇺🇸", "phone_prefix": "+1",
        "first_m": ["James", "Robert", "John", "Michael", "David", "William", "Richard", "Joseph",
                    "Thomas", "Charles", "Christopher", "Daniel", "Matthew", "Anthony", "Joshua"],
        "first_f": ["Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Elizabeth", "Susan",
                    "Jessica", "Sarah", "Karen", "Lisa", "Ashley", "Emily", "Amanda", "Melissa"],
        "last":    ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Taylor"],
        "streets": ["Main St", "Oak Ave", "Maple Dr", "Cedar Ln", "Elm St", "Pine Rd",
                    "Washington Blvd", "Park Ave", "Broadway", "Church St"],
        "cities":  [("New York", "NY", "10001"), ("Los Angeles", "CA", "90001"),
                    ("Chicago", "IL", "60601"), ("Houston", "TX", "77001"),
                    ("Phoenix", "AZ", "85001"), ("Miami", "FL", "33101"),
                    ("Atlanta", "GA", "30301"), ("Boston", "MA", "02101"),
                    ("Seattle", "WA", "98101"), ("Denver", "CO", "80201")],
        "doc_label": "SSN",
        "doc_fn":  lambda: f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}",
        "phone_fn": lambda p: f"{p} ({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
        "zip_extra": "",
    },

    "co": {
        "name": "Colombia", "flag": "🇨🇴", "phone_prefix": "+57",
        "first_m": ["Andrés", "Carlos", "Diego", "Felipe", "Jorge", "Juan", "Luis",
                    "Sebastián", "Daniel", "Santiago", "Camilo", "Alejandro", "Nicolás", "Sergio", "Iván"],
        "first_f": ["María", "Valentina", "Daniela", "Alejandra", "Carolina", "Laura",
                    "Natalia", "Isabella", "Juliana", "Mariana", "Paola", "Sara", "Paula", "Sofía", "Andrea"],
        "last":    ["García", "Martínez", "López", "Rodríguez", "González", "Hernández",
                    "Pérez", "Vargas", "Moreno", "Torres", "Castro", "Jiménez", "Ramos", "Díaz", "Suárez"],
        "streets": ["Calle", "Carrera", "Avenida", "Transversal", "Diagonal"],
        "cities":  [("Bogotá", "Cundinamarca", "110111"), ("Medellín", "Antioquia", "050001"),
                    ("Cali", "Valle del Cauca", "760001"), ("Barranquilla", "Atlántico", "080001"),
                    ("Cartagena", "Bolívar", "130001"), ("Bucaramanga", "Santander", "680001"),
                    ("Pereira", "Risaralda", "660001"), ("Manizales", "Caldas", "170001"),
                    ("Cúcuta", "Norte de Santander", "540001"), ("Santa Marta", "Magdalena", "470001")],
        "doc_label": "Cédula",
        "doc_fn":  lambda: str(random.randint(10_000_000, 1_299_999_999)),
        "phone_fn": lambda p: f"{p} {random.randint(300,320)}{random.randint(1000000,9999999)}",
        "zip_extra": "",
    },

    "mx": {
        "name": "México", "flag": "🇲🇽", "phone_prefix": "+52",
        "first_m": ["José", "Juan", "Carlos", "Luis", "Miguel", "Antonio", "Francisco",
                    "Alejandro", "Fernando", "Javier", "Eduardo", "Roberto", "Ricardo", "Sergio", "Iván"],
        "first_f": ["María", "Ana", "Laura", "Gabriela", "Fernanda", "Guadalupe",
                    "Rosa", "Patricia", "Claudia", "Verónica", "Jessica", "Adriana", "Brenda", "Leticia", "Martha"],
        "last":    ["García", "Hernández", "Martínez", "López", "González", "Pérez",
                    "Rodríguez", "Sánchez", "Ramírez", "Cruz", "Flores", "Torres", "Morales", "Jiménez", "Reyes"],
        "streets": ["Av. Insurgentes", "Blvd. Manuel Ávila Camacho", "Calle", "Privada", "Calzada", "Av. Reforma"],
        "cities":  [("Ciudad de México", "CDMX", "06000"), ("Guadalajara", "Jalisco", "44100"),
                    ("Monterrey", "Nuevo León", "64000"), ("Puebla", "Puebla", "72000"),
                    ("Tijuana", "Baja California", "22000"), ("León", "Guanajuato", "37000"),
                    ("Juárez", "Chihuahua", "32000"), ("Mérida", "Yucatán", "97000"),
                    ("Cancún", "Quintana Roo", "77500"), ("Querétaro", "Querétaro", "76000")],
        "doc_label": "CURP",
        "doc_fn":  lambda: ("".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=4))
                            + str(random.randint(50, 99)) + str(random.randint(1,12)).zfill(2)
                            + str(random.randint(1,28)).zfill(2) + "H"
                            + "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=2))
                            + "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
                            + "".join(random.choices("0123456789", k=2))),
        "phone_fn": lambda p: f"{p} {random.randint(55,99)}{random.randint(10000000,99999999)}",
        "zip_extra": "",
    },

    "br": {
        "name": "Brasil", "flag": "🇧🇷", "phone_prefix": "+55",
        "first_m": ["João", "Pedro", "Lucas", "Mateus", "Gabriel", "Rafael", "Bruno",
                    "Gustavo", "Rodrigo", "Felipe", "Daniel", "Eduardo", "Thiago", "Leonardo", "André"],
        "first_f": ["Ana", "Maria", "Fernanda", "Juliana", "Camila", "Larissa",
                    "Bruna", "Aline", "Amanda", "Vanessa", "Patrícia", "Renata", "Letícia", "Mariana", "Gabriela"],
        "last":    ["Silva", "Santos", "Oliveira", "Souza", "Rodrigues", "Ferreira",
                    "Alves", "Pereira", "Lima", "Gomes", "Costa", "Ribeiro", "Martins", "Carvalho", "Lopes"],
        "streets": ["Rua", "Avenida", "Travessa", "Alameda", "Estrada", "Rodovia"],
        "cities":  [("São Paulo", "SP", "01310-100"), ("Rio de Janeiro", "RJ", "20040-020"),
                    ("Belo Horizonte", "MG", "30112-020"), ("Salvador", "BA", "40015-970"),
                    ("Fortaleza", "CE", "60110-001"), ("Curitiba", "PR", "80020-180"),
                    ("Manaus", "AM", "69005-141"), ("Recife", "PE", "50010-230"),
                    ("Porto Alegre", "RS", "90010-170"), ("Belém", "PA", "66013-190")],
        "doc_label": "CPF",
        "doc_fn":  lambda: f"{random.randint(100,999)}.{random.randint(100,999)}.{random.randint(100,999)}-{random.randint(10,99)}",
        "phone_fn": lambda p: f"{p} ({random.randint(11,99)}) {random.randint(90000,99999)}-{random.randint(1000,9999)}",
        "zip_extra": "",
    },

    "ar": {
        "name": "Argentina", "flag": "🇦🇷", "phone_prefix": "+54",
        "first_m": ["Martín", "Pablo", "Diego", "Facundo", "Matías", "Nicolás",
                    "Agustín", "Santiago", "Federico", "Hernán", "Rodrigo", "Leandro", "Gastón", "Damián", "Ezequiel"],
        "first_f": ["María", "Lucía", "Valentina", "Carolina", "Camila", "Florencia",
                    "Natalia", "Gabriela", "Claudia", "Fernanda", "Ana", "Paula", "Julieta", "Rocío", "Valeria"],
        "last":    ["González", "Rodríguez", "Gómez", "Fernández", "López", "Díaz",
                    "Martínez", "Pérez", "García", "Sánchez", "Romero", "Torres", "Álvarez", "Ruiz", "Ramírez"],
        "streets": ["Av. Corrientes", "Av. Santa Fe", "Calle Florida", "Av. 9 de Julio", "Av. Rivadavia", "Boulevard"],
        "cities":  [("Buenos Aires", "CABA", "1000"), ("Córdoba", "Córdoba", "5000"),
                    ("Rosario", "Santa Fe", "2000"), ("Mendoza", "Mendoza", "5500"),
                    ("La Plata", "Buenos Aires", "1900"), ("Tucumán", "Tucumán", "4000"),
                    ("Mar del Plata", "Buenos Aires", "7600"), ("Salta", "Salta", "4400"),
                    ("Santa Fe", "Santa Fe", "3000"), ("Neuquén", "Neuquén", "8300")],
        "doc_label": "DNI",
        "doc_fn":  lambda: str(random.randint(10_000_000, 49_999_999)),
        "phone_fn": lambda p: f"{p} 11 {random.randint(1000,9999)}-{random.randint(1000,9999)}",
        "zip_extra": "",
    },

    "es": {
        "name": "España", "flag": "🇪🇸", "phone_prefix": "+34",
        "first_m": ["Antonio", "Manuel", "José", "Francisco", "David", "Juan",
                    "Javier", "Carlos", "Miguel", "Alejandro", "Daniel", "Pablo", "Álvaro", "Sergio", "Adrián"],
        "first_f": ["María", "Carmen", "Ana", "Laura", "Isabel", "Marta",
                    "Lucía", "Sara", "Elena", "Cristina", "Nuria", "Patricia", "Sandra", "Raquel", "Paula"],
        "last":    ["García", "Martínez", "López", "González", "Sánchez", "Pérez",
                    "Fernández", "Rodríguez", "Romero", "Alonso", "Torres", "Díaz", "Ruiz", "Moreno", "Jiménez"],
        "streets": ["Calle Mayor", "Gran Vía", "Paseo de la Castellana", "Calle", "Avenida", "Paseo"],
        "cities":  [("Madrid", "Madrid", "28001"), ("Barcelona", "Cataluña", "08001"),
                    ("Valencia", "Valencia", "46001"), ("Sevilla", "Andalucía", "41001"),
                    ("Zaragoza", "Aragón", "50001"), ("Málaga", "Andalucía", "29001"),
                    ("Murcia", "Murcia", "30001"), ("Palma", "Baleares", "07001"),
                    ("Bilbao", "País Vasco", "48001"), ("Alicante", "Valencia", "03001")],
        "doc_label": "DNI",
        "doc_fn":  lambda: f"{random.randint(10000000,99999999)}{random.choice('TRWAGMYFPDXBNJZSQVHLCKE')}",
        "phone_fn": lambda p: f"{p} {random.randint(600,699)}{random.randint(100000,999999)}",
        "zip_extra": "",
    },

    "uk": {
        "name": "United Kingdom", "flag": "🇬🇧", "phone_prefix": "+44",
        "first_m": ["Oliver", "Jack", "Harry", "George", "Noah", "Charlie",
                    "Jacob", "Alfie", "Freddie", "Oscar", "James", "William", "Thomas", "Edward", "Henry"],
        "first_f": ["Olivia", "Amelia", "Isla", "Ava", "Emily", "Sophia",
                    "Grace", "Mia", "Isabella", "Poppy", "Lily", "Charlotte", "Jessica", "Hannah", "Chloe"],
        "last":    ["Smith", "Jones", "Williams", "Brown", "Taylor", "Davies",
                    "Evans", "Wilson", "Thomas", "Roberts", "Johnson", "Lewis", "Walker", "Robinson", "White"],
        "streets": ["High Street", "Church Lane", "Mill Road", "School Lane", "Victoria Road", "Station Road"],
        "cities":  [("London", "England", "EC1A 1BB"), ("Manchester", "England", "M1 1AE"),
                    ("Birmingham", "England", "B1 1BB"), ("Leeds", "England", "LS1 1BA"),
                    ("Glasgow", "Scotland", "G1 1PP"), ("Liverpool", "England", "L1 1JD"),
                    ("Edinburgh", "Scotland", "EH1 1YZ"), ("Bristol", "England", "BS1 1AA"),
                    ("Sheffield", "England", "S1 1DA"), ("Cardiff", "Wales", "CF10 1AA")],
        "doc_label": "NI",
        "doc_fn":  lambda: (f"{''.join(random.choices('ABCEGHJKLMNOPRSTWXYZ', k=2))}"
                            f"{random.randint(100000, 999999)}"
                            f"{random.choice('ABCD')}"),
        "phone_fn": lambda p: f"{p} 7{random.randint(100,999)} {random.randint(100000,999999)}",
        "zip_extra": "",
    },

    "ca": {
        "name": "Canada", "flag": "🇨🇦", "phone_prefix": "+1",
        "first_m": ["Liam", "Noah", "Lucas", "Oliver", "Ethan", "Mason",
                    "William", "James", "Alexander", "Jacob", "Logan", "Daniel", "Elijah", "Aiden", "Benjamin"],
        "first_f": ["Emma", "Olivia", "Sophia", "Ava", "Isabella", "Mia",
                    "Charlotte", "Amelia", "Emily", "Abigail", "Harper", "Ella", "Madison", "Scarlett", "Sofia"],
        "last":    ["Smith", "Brown", "Tremblay", "Martin", "Roy", "Wilson",
                    "MacDonald", "Taylor", "Campbell", "Anderson", "Johnson", "Williams", "Lee", "Thompson", "White"],
        "streets": ["Maple Ave", "Oak Street", "King St", "Queen St", "Main Street", "Yonge St"],
        "cities":  [("Toronto", "ON", "M5H 2N2"), ("Vancouver", "BC", "V6B 4N6"),
                    ("Montreal", "QC", "H2X 1Y9"), ("Calgary", "AB", "T2P 2M5"),
                    ("Ottawa", "ON", "K1P 5G3"), ("Edmonton", "AB", "T5J 3R8"),
                    ("Winnipeg", "MB", "R3C 0V8"), ("Quebec City", "QC", "G1R 4S9"),
                    ("Hamilton", "ON", "L8P 4S8"), ("Halifax", "NS", "B3J 3T2")],
        "doc_label": "SIN",
        "doc_fn":  lambda: f"{random.randint(100,999)}-{random.randint(100,999)}-{random.randint(100,999)}",
        "phone_fn": lambda p: f"{p} ({random.randint(416,905)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
        "zip_extra": "",
    },

    "de": {
        "name": "Deutschland", "flag": "🇩🇪", "phone_prefix": "+49",
        "first_m": ["Thomas", "Michael", "Andreas", "Stefan", "Christian", "Peter",
                    "Markus", "Tobias", "Sebastian", "Daniel", "Jan", "Lukas", "Florian", "Jonas", "Felix"],
        "first_f": ["Maria", "Anna", "Laura", "Julia", "Lena", "Sarah",
                    "Katharina", "Sabine", "Monika", "Sandra", "Petra", "Claudia", "Nicole", "Christina", "Hannah"],
        "last":    ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer",
                    "Wagner", "Becker", "Schulz", "Hoffmann", "Schäfer", "Koch", "Bauer", "Richter", "Klein"],
        "streets": ["Hauptstraße", "Schillerstraße", "Bahnhofstraße", "Gartenstraße", "Waldstraße", "Kirchstraße"],
        "cities":  [("Berlin", "Berlin", "10115"), ("Hamburg", "Hamburg", "20095"),
                    ("München", "Bayern", "80331"), ("Köln", "NRW", "50667"),
                    ("Frankfurt", "Hessen", "60311"), ("Stuttgart", "BW", "70173"),
                    ("Düsseldorf", "NRW", "40213"), ("Dortmund", "NRW", "44135"),
                    ("Leipzig", "Sachsen", "04109"), ("Bremen", "Bremen", "28195")],
        "doc_label": "Ausweis-Nr.",
        "doc_fn":  lambda: ("".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=1))
                            + "".join(random.choices("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=8))),
        "phone_fn": lambda p: f"{p} {random.randint(30,9999)} {random.randint(1000000,9999999)}",
        "zip_extra": "",
    },

    "fr": {
        "name": "France", "flag": "🇫🇷", "phone_prefix": "+33",
        "first_m": ["Jean", "Pierre", "Michel", "André", "Philippe", "Alain",
                    "Nicolas", "Luc", "François", "Thomas", "Antoine", "Julien", "Mathieu", "Guillaume", "Sébastien"],
        "first_f": ["Marie", "Nathalie", "Isabelle", "Sophie", "Claire", "Julie",
                    "Camille", "Émilie", "Laure", "Charlotte", "Lucie", "Cécile", "Amélie", "Marine", "Alice"],
        "last":    ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard",
                    "Petit", "Durand", "Leroy", "Moreau", "Simon", "Laurent", "Lefebvre", "Michel", "Garcia"],
        "streets": ["Rue de la Paix", "Avenue des Champs-Élysées", "Boulevard", "Rue", "Allée", "Impasse"],
        "cities":  [("Paris", "Île-de-France", "75001"), ("Marseille", "PACA", "13001"),
                    ("Lyon", "Auvergne-Rhône-Alpes", "69001"), ("Toulouse", "Occitanie", "31000"),
                    ("Nice", "PACA", "06000"), ("Nantes", "PDL", "44000"),
                    ("Strasbourg", "Grand Est", "67000"), ("Bordeaux", "Nouvelle-Aquitaine", "33000"),
                    ("Montpellier", "Occitanie", "34000"), ("Lille", "Hauts-de-France", "59000")],
        "doc_label": "CNI",
        "doc_fn":  lambda: (str(random.randint(1,9))
                            + str(random.randint(50,99))
                            + "".join(random.choices("0123456789", k=9))),
        "phone_fn": lambda p: f"{p} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)} {random.randint(10,99)}",
        "zip_extra": "",
    },
}

# Aliases de país (nombre → código)
_ALIASES: dict[str, str] = {
    "colombia": "co", "col": "co",
    "mexico": "mx", "méxico": "mx", "mex": "mx",
    "brasil": "br", "brazil": "br",
    "argentina": "ar",
    "spain": "es", "españa": "es", "espana": "es",
    "uk": "uk", "england": "uk", "britain": "uk", "reino unido": "uk",
    "canada": "ca", "canadá": "ca",
    "germany": "de", "alemania": "de", "deutschland": "de",
    "france": "fr", "francia": "fr",
    "us": "us", "usa": "us", "estados unidos": "us", "united states": "us",
}


def resolve_country(raw: str) -> str:
    """Convierte nombre/alias a código de 2 letras. Devuelve 'us' si no encuentra."""
    key = raw.lower().strip()
    if key in _COUNTRIES:
        return key
    return _ALIASES.get(key, "us")


def generate_fake_identity(country_code: str = "us") -> dict:
    """Genera identidad falsa para el país especificado."""
    code = resolve_country(country_code)
    data = _COUNTRIES.get(code, _COUNTRIES["us"])

    gender     = random.choice(["M", "F"])
    first_name = random.choice(data["first_m"] if gender == "M" else data["first_f"])
    last_name  = random.choice(data["last"])

    # Fecha de nacimiento (18-65 años)
    today    = datetime.now()
    min_date = today - timedelta(days=65 * 365)
    max_date = today - timedelta(days=18 * 365)
    dob      = min_date + timedelta(days=random.randint(0, (max_date - min_date).days))

    # Ciudad, estado, zip
    city, state, zip_code = random.choice(data["cities"])

    # Dirección
    street = random.choice(data["streets"])
    if code in ("co", "mx"):
        # Formato latinoamericano: Calle 45 # 23-67
        num_a = random.randint(1, 150)
        num_b = random.randint(1, 99)
        num_c = random.randint(1, 99)
        address = f"{street} {num_a} #{num_b}-{num_c}"
    elif code in ("br",):
        address = f"{street} {random.choice(['das Flores','da Liberdade','XV de Novembro','Sete de Setembro'])}, {random.randint(1,2000)}"
    else:
        num = random.randint(1, 9999)
        apt = random.choice(["", f" Apt {random.randint(1,99)}", ""])
        address = f"{num} {street}{apt}"

    # Email
    email_user = f"{first_name.lower()}{last_name.lower()[:3]}{random.randint(10, 999)}"
    email      = f"{email_user}@{random.choice(EMAIL_DOMAINS)}"

    # Teléfono
    phone = data["phone_fn"](data["phone_prefix"])

    # Documento
    doc_label = data["doc_label"]
    doc_num   = data["doc_fn"]()

    # IP
    ip = f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"

    # User Agent
    cv  = random.choice(CHROME_VERS)
    ua  = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{cv}.0.0.0 Safari/537.36"

    return {
        "first_name":  first_name,
        "last_name":   last_name,
        "full_name":   f"{first_name} {last_name}",
        "gender":      gender,
        "dob":         dob.strftime("%d/%m/%Y"),
        "age":         (today - dob).days // 365,
        "email":       email,
        "phone":       phone,
        "doc_label":   doc_label,
        "doc_num":     doc_num,
        "address":     address,
        "city":        city,
        "state":       state,
        "zip_code":    zip_code,
        "country":     data["name"],
        "country_flag": data["flag"],
        "ip":          ip,
        "user_agent":  ua,
    }


def list_countries() -> list[tuple[str, str, str]]:
    """Devuelve lista de (código, nombre, flag) de países disponibles."""
    return [(code, d["name"], d["flag"]) for code, d in _COUNTRIES.items()]
