CHORD_SHAPES = {
    # Maiores
    "A": "x02220", "B": "x24442", "C": "x32010", "D": "xx0232", "E": "022100", "F": "133211", "G": "320003",
    "A#": "x13331", "C#": "x46664", "D#": "xx1343", "F#": "244322", "G#": "466544",
    "Bb": "x13331", "Db": "x46664", "Eb": "xx1343", "Gb": "244322", "Ab": "466544",

    # Menores
    "Am": "x02210", "Bm": "x24432", "Cm": "x35543", "Dm": "xx0231", "Em": "022000", "Fm": "133111", "Gm": "355333",
    "A#m": "x13321", "C#m": "x46654", "D#m": "xx1342", "F#m": "244222", "G#m": "466444",
    "Bbm": "x13321", "Dbm": "x46654", "Ebm": "xx1342", "Gbm": "244222", "Abm": "466444",

    # Sétima Maior
    "Amaj7": "x02120", "Bmaj7": "x24342", "Cmaj7": "x32000", "Dmaj7": "xx0222", "Emaj7": "021100", "Fmaj7": "xx3210", "Gmaj7": "320002",
    "C#maj7": "x46564", "F#maj7": "2x332x",
    
    # Sétima Menor
    "Am7": "x02010", "Bm7": "x24232", "Cm7": "x35343", "Dm7": "xx0211", "Em7": "022030", "Fm7": "131111", "Gm7": "353333",
    "F#m7": "242222", "C#m7": "x46454", "G#m7": "464444", "Bbm7": "x13121", "Ebm7": "xx1322",

    # Sétima Dominante
    "A7": "x02020", "B7": "x21202", "C7": "x32310", "D7": "xx0212", "E7": "020100", "F7": "131211", "G7": "320001",
    "F#7": "242322", "C#7": "x46464", "G#7": "464544", "Bb7": "x13131", "Eb7": "xx1323",

    # Sus / Acréscimos
    "A4": "x02230", "D4": "xx0233", "E4": "022200",
    "Asus4": "x02230", "Dsus4": "xx0233", "Esus4": "022200",
    "A9": "x02423", "C9": "x3233x", "D9": "x5455x", "E9": "022102", "G9": "3x0201"
}

def get_chord_shape(chord_name: str):
    """
    Retorna o padrão de trastes (ex: 'x02220') para o acorde dado,
    ou None se não for encontrado.
    """
    # Limpezas básicas caso o Whisper/analisador traga variações
    chord_name = chord_name.replace("min", "m").replace("maj", "maj")
    return CHORD_SHAPES.get(chord_name)
