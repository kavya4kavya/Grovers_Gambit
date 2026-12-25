import math
import random
from itertools import product
from collections import Counter

import pandas as pd
import streamlit as st
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

st.set_page_config(page_title="Grover's Gambit", page_icon="⚛️", layout="wide", initial_sidebar_state="collapsed")

COLORS = ["R", "G", "B", "Y"]
COLOR_NAMES = {"R": "Ruby", "G": "Emerald", "B": "Sapphire", "Y": "Gold"}
COLOR_EMOJI = {"R": "🔴", "G": "🟢", "B": "🔵", "Y": "🟡"}
COLOR_HEX = {"R": "#ff4057", "G": "#20d58a", "B": "#3997ff", "Y": "#ffc43d"}
ALL_CODES = ["".join(code) for code in product(COLORS, repeat=3)]
CODE_TO_INDEX = {code: i for i, code in enumerate(ALL_CODES)}

def get_feedback(secret, guess):
    """Return black and white peg counts."""

    black = sum(
        a == b
        for a, b in zip(secret, guess)
    )

    secret_counts = Counter(secret)
    guess_counts = Counter(guess)

    total_matches = sum(
        min(secret_counts[c], guess_counts[c])
        for c in COLORS
    )

    white = total_matches - black

    return black, white


def filter_candidates(guesses, clues):
    """Find codes consistent with all previous clues."""

    candidates = []

    for candidate in ALL_CODES:
        valid = all(
            get_feedback(candidate, guess) == clue
            for guess, clue in zip(guesses, clues)
        )

        if valid:
            candidates.append(candidate)

    return candidates


def format_code(code):
    return " ".join(
        COLOR_EMOJI[c] for c in code
    )


# =====================================================
# GROVER QUANTUM SEARCH
# =====================================================

def apply_oracle(qc, candidates):
    """
    Phase oracle marking every valid candidate.

    Six qubits represent 64 possible codes.
    """

    for code in candidates:

        index = CODE_TO_INDEX[code]
        bits = format(index, "06b")[::-1]

        # Transform target basis state into |111111>
        for q, bit in enumerate(bits):
            if bit == "0":
                qc.x(q)

        # Multi-controlled phase flip
        qc.h(5)
        qc.mcx(list(range(5)), 5)
        qc.h(5)

        # Undo transformation
        for q, bit in enumerate(bits):
            if bit == "0":
                qc.x(q)


def apply_diffuser(qc):
    """Grover amplitude amplification operator."""

    qc.h(range(6))
    qc.x(range(6))

    qc.h(5)
    qc.mcx(list(range(5)), 5)
    qc.h(5)

    qc.x(range(6))
    qc.h(range(6))


def grover_search(candidates, shots=2048):

    N = 64
    M = len(candidates)

    if M == 0:
        return None, {}, 0, None

    if M == N:
        return None, {}, 0, None

    # Optimal approximate Grover iteration count
    iterations = max(
        0,
        round(
            (math.pi / 4) * math.sqrt(N / M) - 0.5
        )
    )

    qc = QuantumCircuit(6, 6)

    # Uniform superposition over 64 states
    qc.h(range(6))

    # Repeat oracle + diffuser
    for _ in range(iterations):
        apply_oracle(qc, candidates)
        apply_diffuser(qc)

    qc.measure(range(6), range(6))

    simulator = AerSimulator()

    compiled = transpile(qc, simulator)

    result = simulator.run(
        compiled,
        shots=shots
    ).result()

    counts = result.get_counts()

    # Find the most frequently measured VALID candidate
    valid_counts = {}

    for bitstring, frequency in counts.items():
        index = int(bitstring, 2)
        code = ALL_CODES[index]

        if code in candidates:
            valid_counts[code] = frequency

    answer = (
        max(valid_counts, key=valid_counts.get)
        if valid_counts else None
    )

    return answer, counts, iterations, qc



# =====================================================
# GROVER'S GAMBIT — SESSION STATE
# =====================================================

def new_game():
    st.session_state.secret = "".join(random.choices(COLORS, k=3))
    st.session_state.guesses = []
    st.session_state.clues = []
    st.session_state.quantum_guesses = []
    st.session_state.quantum_clues = []
    st.session_state.selected_code = []
    st.session_state.game_over = False
    st.session_state.won = False
    st.session_state.quantum_result = None
    st.session_state.quantum_counts = {}
    st.session_state.quantum_circuit = None
    st.session_state.quantum_iterations = 0
    st.session_state.quantum_candidates = 64


if "secret" not in st.session_state:
    new_game()


def clear_quantum_result():
    st.session_state.quantum_result = None
    st.session_state.quantum_counts = {}
    st.session_state.quantum_circuit = None
    st.session_state.quantum_iterations = 0


# =====================================================
# CARTOON STORYBOOK THEME
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&family=Nunito:wght@400;600;700;800;900&display=swap');
:root { --gold:#ffd36b; --violet:#a94cff; --cyan:#45eaff; --cream:#fff3df; }
.stApp {
 background: radial-gradient(ellipse at 50% 0%,rgba(133,65,190,.38),transparent 42%),
 linear-gradient(145deg,#17102d,#241541 52%,#101b3d);
 color:var(--cream); font-family:'Nunito',sans-serif;
}
[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1450px;padding-top:1.2rem;padding-bottom:2rem;}
h1,h2,h3 {font-family:'Fredoka',sans-serif!important;}
h1 {text-align:center;color:#ffe27a;font-size:clamp(2.8rem,6vw,5rem)!important;
 text-shadow:0 4px 0 #8d3e9f,0 7px 18px #08051b;letter-spacing:.5px;}
h2 {color:#fff0c6!important;} h3 {color:#ffe08a!important;}
.hero-sub {text-align:center;color:#f5d8ff;font-weight:800;font-size:1.1rem;}
.ribbon {width:fit-content;margin:8px auto 14px;padding:7px 25px;
 background:linear-gradient(#ffebaa,#ffb94e);border:3px solid #fff0bd;
 border-radius:14px 5px;color:#4a2454;font:700 1.1rem 'Fredoka';
 box-shadow:0 5px 0 #a6533b;transform:rotate(-1deg);}
.note {background:#25163c;border:2px solid #9b61c8;border-radius:17px;
 padding:13px 16px;min-height:112px;box-shadow:0 5px 0 #10091e;}
.note b {color:#ffd875;font:700 1.1rem 'Fredoka';}
.note p {margin:4px 0;color:#fff1e7;font-size:.9rem;}
.panel-title {display:inline-block;padding:7px 21px;margin-bottom:12px;border:2px solid #ffca68;
 border-radius:22px;background:linear-gradient(#56306d,#321c50);color:#ffe18c;
 font:700 1.55rem 'Fredoka';box-shadow:0 4px 0 #20102e;}
.qtitle {border-color:#d18bff;color:#f4d9ff;}
.copy {color:#e9dff5;font-weight:800;margin:5px 0 12px;}
.slotrow {display:flex;justify-content:center;gap:13px;margin:14px 0 17px;}
.slot {width:72px;height:72px;border-radius:19px;display:flex;align-items:center;justify-content:center;
 background:#17122d;border:3px solid #ffcf65;box-shadow:inset 0 4px 10px #0008,0 5px 0 #100b22;font-size:2rem;}
.empty {color:#917da8;border-style:dashed;font-size:1.7rem;}
.history {background:#120e2acc;border:1px solid #76529e;border-radius:13px;padding:9px 12px;margin:7px 0;}
.feedback {display:inline-block;width:13px;height:13px;border-radius:50%;margin:2px;border:1px solid white;}
.black {background:#080711;} .white {background:#fff0e8;}
.stat {background:linear-gradient(135deg,#251d4f,#18234e);border:1px solid #6c5ac4;border-radius:14px;padding:11px;text-align:center;}
.statlabel {color:#d6c9ec;font-size:.78rem;font-weight:900;}
.statvalue {color:#fff2bd;font:700 1.55rem 'Fredoka';}
.banner {background:linear-gradient(135deg,#162b5b,#231749);border:2px solid #46e8ff;border-radius:15px;padding:13px;text-align:center;margin:12px 0;}
.winner {text-align:center;background:#103b42;border:2px solid #54e8bd;border-radius:18px;
 color:#d5ff85;font:700 1.6rem 'Fredoka';padding:12px;margin:15px auto;}
.footer {text-align:center;background:#22143c;border:2px solid #9c53dc;border-radius:30px;
 padding:10px;color:#fff0d1;font-weight:900;margin-top:14px;}
div.stButton>button {border-radius:14px!important;border:2px solid #d69aff!important;
 background:linear-gradient(#a94cff,#7130bd)!important;color:white!important;
 font-family:'Fredoka',sans-serif!important;font-size:1rem!important;font-weight:700!important;
 min-height:2.7rem;box-shadow:0 4px 0 #3c1c68,0 7px 13px #0004!important;}
div.stButton>button:hover {filter:brightness(1.14);transform:translateY(-2px);}
div[data-testid="stButton"]:has(button[kind="primary"])>button {
 background:linear-gradient(#ffd76b,#ff963e)!important;border-color:#fff0a8!important;
 color:#39203e!important;box-shadow:0 4px 0 #9e4c35!important;}
div[data-testid="stMetric"] {background:#231944;border:1px solid #72549e;border-radius:13px;padding:9px;}
[data-testid="stMetricLabel"] {color:#d7c5ec!important;}
[data-testid="stMetricValue"] {color:#ffe18c!important;font-family:'Fredoka'!important;}
[data-testid="stExpander"] {background:#1d1538;border:1px solid #6e4a91;border-radius:13px;}
</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown("<h1>Grover's Gambit</h1>", unsafe_allow_html=True)
st.markdown('<div class="ribbon">A QUANTUM MASTERMIND CHALLENGE</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">Crack the secret code with logic, luck and Grover’s algorithm!</div>',
    unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)
player_col, quantum_col = st.columns(2, gap="large")


# =====================================================
# PLAYER PANEL — CLICK TO FILL THREE PEGS
# =====================================================

with player_col:
    st.markdown('<div class="panel-title">🧙 PLAYER</div>', unsafe_allow_html=True)
    st.markdown('<div class="copy">Your turn! Build a three-color combination.</div>', unsafe_allow_html=True)

    selected = st.session_state.selected_code
    slots_html = "".join(
        f'<div class="slot">{COLOR_EMOJI[selected[i]]}</div>' if i < len(selected)
        else '<div class="slot empty">＋</div>'
        for i in range(3)
    )
    st.markdown(f'<div class="slotrow">{slots_html}</div>', unsafe_allow_html=True)
    st.markdown('<div class="copy" style="text-align:center">TAP A COLOR TO FILL THE NEXT SLOT</div>', unsafe_allow_html=True)

    color_cols = st.columns(4)
    for i, color in enumerate(COLORS):
        with color_cols[i]:
            if st.button(
                COLOR_EMOJI[color], key=f"choose_{color}",
                use_container_width=True,
                disabled=len(selected) >= 3 or st.session_state.game_over,
                help=f"Choose {COLOR_NAMES[color]}",
            ):
                st.session_state.selected_code.append(color)
                st.rerun()

    clear_col, submit_col = st.columns([1, 1.65])
    with clear_col:
        if st.button("↶ Clear", use_container_width=True, disabled=not selected):
            st.session_state.selected_code = []
            st.rerun()
    with submit_col:
        if st.button(
            "▶ Submit Guess", type="primary", use_container_width=True,
            disabled=len(selected) != 3 or st.session_state.game_over,
        ):
            # Human submits their chosen code.
            guess = "".join(st.session_state.selected_code)
            clue = get_feedback(st.session_state.secret, guess)
            st.session_state.guesses.append(guess)
            st.session_state.clues.append(clue)

            # Quantum submits independently using only its own clue history.
            quantum_candidates = filter_candidates(
                st.session_state.quantum_guesses,
                st.session_state.quantum_clues,
            )

            # First turn: all 64 states are possible, so make an initial probe.
            # Later turns: run Grover against the quantum player's own candidates.
            if len(quantum_candidates) == 64:
                quantum_guess = random.choice(ALL_CODES)
                q_counts, q_iterations, q_circuit = {}, 0, None
            elif len(quantum_candidates) == 1:
                quantum_guess = quantum_candidates[0]
                q_counts, q_iterations, q_circuit = {}, 0, None
            else:
                quantum_guess, q_counts, q_iterations, q_circuit = grover_search(
                    quantum_candidates
                )
                if quantum_guess is None:
                    quantum_guess = random.choice(quantum_candidates)

            quantum_clue = get_feedback(st.session_state.secret, quantum_guess)
            st.session_state.quantum_guesses.append(quantum_guess)
            st.session_state.quantum_clues.append(quantum_clue)

            st.session_state.quantum_result = quantum_guess
            st.session_state.quantum_counts = q_counts
            st.session_state.quantum_circuit = q_circuit
            st.session_state.quantum_iterations = q_iterations
            st.session_state.quantum_candidates = len(quantum_candidates)
            st.session_state.selected_code = []

            if clue[0] == 3 or quantum_clue[0] == 3:
                st.session_state.game_over = True
                st.session_state.won = clue[0] == 3
            elif len(st.session_state.guesses) >= 6:
                st.session_state.game_over = True

            st.rerun()

    st.markdown("<br><div class='copy'>🗝️ GUESS HISTORY</div>", unsafe_allow_html=True)
    if not st.session_state.guesses:
        st.markdown('<div class="history">Your attempts will appear here. Make your first move!</div>', unsafe_allow_html=True)
    for i, (guess, clue) in enumerate(zip(st.session_state.guesses, st.session_state.clues), 1):
        black, white = clue
        pegs = '<span class="feedback black"></span>' * black + '<span class="feedback white"></span>' * white
        code = " ".join(COLOR_EMOJI[x] for x in guess)
        st.markdown(
            f'<div class="history"><b>#{i}</b> &nbsp; {code}'
            f'<span style="float:right">{pegs}</span><br><small>{black} black · {white} white</small></div>',
            unsafe_allow_html=True,
        )


# =====================================================
# QUANTUM PANEL
# =====================================================

with quantum_col:
    st.markdown('<div class="panel-title qtitle">⚛️ QUANTUM (GROVER)</div>', unsafe_allow_html=True)
    st.markdown('<div class="copy">Grover searches using only its own previous guesses and feedback.</div>', unsafe_allow_html=True)

    # Keep Grover's search space completely independent from the human's clues.
    # Its candidate set is derived only from Grover's own guesses and feedback.
    candidates = filter_candidates(
        st.session_state.quantum_guesses,
        st.session_state.quantum_clues,
    )
    count = len(candidates)
    s1, s2, s3 = st.columns(3)
    s1.markdown(f'<div class="stat"><div class="statlabel">CANDIDATES LEFT</div><div class="statvalue">{count}/64</div></div>', unsafe_allow_html=True)
    s2.markdown(f'<div class="stat"><div class="statlabel">GROVER ROUNDS</div><div class="statvalue">{st.session_state.quantum_iterations}</div></div>', unsafe_allow_html=True)
    s3.markdown('<div class="stat"><div class="statlabel">QUBITS USED</div><div class="statvalue">6</div></div>', unsafe_allow_html=True)
    st.progress(count / 64 if count else 0.0)

    st.markdown('<div class="banner"><b>🪄 QUANTUM’S BEST CANDIDATE</b>', unsafe_allow_html=True)
    if st.session_state.quantum_result:
        answer = st.session_state.quantum_result
        st.markdown(
            '<div class="slotrow">' +
            "".join(f'<div class="slot">{COLOR_EMOJI[x]}</div>' for x in answer) +
            '</div>', unsafe_allow_html=True
        )
        if answer == st.session_state.secret:
            st.success("Grover found the secret code!")
        else:
            st.info("Valid candidate found. More clues may be needed to identify the secret uniquely.")
    elif not st.session_state.guesses:
        st.write("Make a guess first to give the quantum solver clues.")
    elif count == 0:
        st.write("No candidates match the clues. Check the game history.")
    else:
        st.write("Your quantum candidate will appear here after the search.")

    st.markdown("<br><div class='copy'>🧠 GROVER'S GUESS HISTORY</div>", unsafe_allow_html=True)
    if not st.session_state.quantum_guesses:
        st.markdown('<div class="history">Grover’s submitted guesses will appear here.</div>', unsafe_allow_html=True)
    for i, (q_guess, q_clue) in enumerate(
        zip(st.session_state.quantum_guesses, st.session_state.quantum_clues), 1
    ):
        q_black, q_white = q_clue
        q_pegs = '<span class="feedback black"></span>' * q_black + '<span class="feedback white"></span>' * q_white
        q_code = " ".join(COLOR_EMOJI[x] for x in q_guess)
        st.markdown(
            f'<div class="history"><b>#{i}</b> &nbsp; {q_code}'
            f'<span style="float:right">{q_pegs}</span><br><small>{q_black} black · {q_white} white</small></div>',
            unsafe_allow_html=True,
        )

    # Optional experiment details stay tucked beneath Grover's history.
    if st.session_state.quantum_counts:
        with st.expander("📊 View measurement results"):
            histogram = pd.DataFrame([
                {"State": state, "Shots": frequency}
                for state, frequency in sorted(
                    st.session_state.quantum_counts.items(),
                    key=lambda item: item[1], reverse=True
                )[:12]
            ])
            st.bar_chart(
                histogram.set_index("State"),
                color="#b86cff",
                height=190,
            )

    if st.session_state.quantum_circuit:
        with st.expander("🔬 Inspect quantum circuit"):
            st.code(
                st.session_state.quantum_circuit.draw(output="text"),
                language="text",
            )



# =====================================================
# GAME STATUS AND FOOTER
# =====================================================

if st.session_state.game_over:
    if st.session_state.won:
        st.markdown('<div class="winner">👑 CODE CRACKED! YOU WIN!</div>', unsafe_allow_html=True)
        st.balloons()
    elif st.session_state.quantum_clues and st.session_state.quantum_clues[-1][0] == 3:
        st.markdown('<div class="winner">⚛️ GROVER CRACKED THE CODE!</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="winner">✨ THE CODE ESCAPED — TRY AGAIN!</div>', unsafe_allow_html=True)
    st.markdown(
        '<div style="text-align:center;font-size:1.1rem">Secret code: ' +
        " ".join(COLOR_EMOJI[x] for x in st.session_state.secret) +
        '</div>', unsafe_allow_html=True
    )

st.markdown(
    '<div class="footer">SEARCH SPACE: 64 &nbsp; ✦ &nbsp; CODE LENGTH: 3'
    ' &nbsp; ✦ &nbsp; COLORS: 4 &nbsp; ✦ &nbsp; QUBITS: 6</div>',
    unsafe_allow_html=True,
)
_, mid, _ = st.columns([1, 1, 1])
with mid:
    if st.button("🔄 NEW GAME", type="primary", use_container_width=True):
        new_game()
        st.rerun()

st.caption(
    "Grover's Gambit · Streamlit + Qiskit + Aer. Quantum execution is simulated "
    "on a classical computer. The oracle is generated from classically filtered "
    "candidates; this demonstrates Grover amplification, not quantum advantage."
)
