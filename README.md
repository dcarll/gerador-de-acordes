# 🎵 ChordLens — Analisador de Acordes & Partitura

Aplicativo desktop moderno para extrair acordes, detectar BPM e tonalidade de músicas (MP3, WAV) e vídeos (MP4). Gera partitura visual e permite exportar cifras em PDF e TXT.

---

## 📦 Instalação

### Pré-requisitos
- Python 3.10 ou superior
- pip atualizado

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. (Opcional) Para suporte a MP4/vídeo

Instale o **FFmpeg** no seu sistema:

- **Windows**: Baixe em https://ffmpeg.org/download.html e adicione ao PATH  
- **macOS**: `brew install ffmpeg`  
- **Linux**: `sudo apt install ffmpeg`

---

## ▶️ Como executar

```bash
python main.py
```

---

## 🎛️ Como usar

1. **Abra um arquivo** — clique na zona de upload ou arraste um arquivo MP3, MP4, WAV, OGG ou FLAC
2. **Clique em "Analisar Música"** — aguarde a análise (pode levar alguns segundos dependendo do tamanho)
3. **Veja os resultados**:
   - **Tom / Clave**: a tonalidade detectada da música
   - **BPM**: andamento (batidas por minuto)
   - **Lista de acordes**: progressão com timestamps
   - **Partitura visual**: grade de acordes com cores por tipo
4. **Exporte**:
   - 📄 **Salvar Partitura (PDF)** — partitura visual em PDF estilizado
   - 📝 **Salvar Acordes (TXT)** — lista completa de acordes em texto
   - 🎹 **Salvar Cifra (PDF)** — cifra formatada em PDF com progressão simplificada

---

## 🎨 Tipos de acordes detectados

| Símbolo  | Tipo              |
|----------|-------------------|
| `C`      | Maior (major)     |
| `Cm`     | Menor (minor)     |
| `Cdim`   | Diminuto          |
| `Caug`   | Aumentado         |
| `C7`     | Sétima dominante  |
| `Cmaj7`  | Sétima maior      |
| `Cm7`    | Menor com sétima  |
| `Csus2`  | Suspensa 2        |
| `Csus4`  | Suspensa 4        |

---

## ⚠️ Observações

- A precisão da detecção depende da qualidade do áudio e da complexidade da música
- Músicas com muito vocal ou percussão podem ter detecção menos precisa
- Para melhores resultados, use faixas instrumentais ou com pouco ruído de fundo
- O app detecta os **primeiros 32 acordes únicos** para a partitura visual

---

## 🛠️ Arquivos do projeto

```
chord_analyzer/
├── main.py          # Interface gráfica (Flet)
├── analyzer.py      # Engine de análise de áudio (librosa)
├── exporter.py      # Exportação PDF e TXT (reportlab)
├── requirements.txt # Dependências Python
└── README.md        # Este arquivo
```

---

## 📚 Tecnologias utilizadas

- **[Flet](https://flet.dev/)** — Interface gráfica multiplataforma em Python
- **[librosa](https://librosa.org/)** — Análise de áudio e música
- **[ReportLab](https://www.reportlab.com/)** — Geração de PDFs
- **[matplotlib](https://matplotlib.org/)** — Visualizações e partitura gráfica
- **[MoviePy](https://zulko.github.io/moviepy/)** — Extração de áudio de vídeos MP4
