import streamlit as st
import os

# ===== Convert "hh:mm" string to decimal hours =====
def time_to_hours(time_str):
    try:
        hours, minutes = map(int, time_str.split(":"))
        return hours + minutes / 60
    except:
        st.error("Invalid time format. Example: 6:23")
        return None

# ===== Calculate new Anki cards (Improved and more intuitive logic) =====
def calculate_new_cards(input_hours, anki_hours, total_cards, due_cards, input_part, anki_part,
                        safe_min=10, safe_max=9999):
    """
    Calculates the ideal number of new Anki cards based on a more intuitive logic
    that removes the arbitrary 6-hour standard for input time.

    The new logic is:
    1. Calculate your average review speed from yesterday.
    2. Determine the total Anki time for today based on your ideal ratio and yesterday's total study time.
    3. Subtract the estimated time for today's due review cards.
    4. Use the remaining time to calculate how many new cards you can do.
    """
    # Prevent division by zero if yesterday's Anki time or cards were zero.
    if anki_hours <= 0 or total_cards <= 0:
        st.warning("Yesterday's Anki time or total cards is zero. Cannot calculate speed. Defaulting to safe minimum.")
        return safe_min

    # 1. Calculate average time per card from yesterday's session
    avg_sec_per_card = (anki_hours * 3600) / total_cards

    # 2. Determine today's total target Anki time based on the ideal ratio
    total_study_hours = input_hours + anki_hours
    # Prevent division by zero if ratio is invalid
    if (input_part + anki_part) == 0:
        st.error("The sum of ratio parts cannot be zero.")
        return safe_min
    target_anki_hours = total_study_hours * (anki_part / (input_part + anki_part))
    target_anki_sec = target_anki_hours * 3600

    # 3. Calculate time needed for today's due cards
    review_time_sec = due_cards * avg_sec_per_card

    # 4. Calculate time available for new cards (cannot be negative)
    new_card_time_sec = max(0, target_anki_sec - review_time_sec)

    # 5. Calculate how many new cards can be done in the available time
    new_cards = int(new_card_time_sec / avg_sec_per_card)

    # 6. Apply safety limits
    # If reviews fill up the available time, the result (e.g., 0) should be respected.
    # The minimum of 10 should only apply if there are no reviews due.
    if due_cards > 0:
        return min(safe_max, new_cards)
    else:
        return max(safe_min, min(safe_max, new_cards))


# ===== Load last ratio =====
if os.path.exists("last_ratio.txt"):
    try:
        last_ratio = open("last_ratio.txt").read().strip()
    except:
        last_ratio = "4:1"
else:
    last_ratio = "4:1"

st.title("New Card Limit Calculator / 新規カード上限計算")

# Set defaults to match the user's scenario for easy testing
input_time = st.text_input("昨日Inputに使った時間 / Yesterday's Input time (例: 2:00)", "4:00")
anki_time = st.text_input("昨日暗記カードにかかった時間 / Yesterday's Anki time (例: 0:30)", "1:00")
ratio_input = st.text_input("理想のInput:暗記カードの比率 / The ideal input:Anki ratio (例: 4:1)", last_ratio)
total_cards = st.number_input("昨日の総レビュー枚数 (新規+復習) / Total cards reviewed yesterday (new + review)", min_value=1, value=30)
due_cards = st.number_input("今日が期限のカード枚数 / Cards due today", min_value=0, value=0)

# ===== 計算ボタン =====
if st.button("Calculate / 計算"):
    input_hours = time_to_hours(input_time)
    anki_hours = time_to_hours(anki_time)
    
    # Default ratio in case of error
    input_part = 4.0
    anki_part = 1.0
    try:
        parts = ratio_input.split(":")
        if len(parts) == 2:
            input_part, anki_part = map(float, parts)
        else:
            st.error("Invalid ratio format. Example: 4:1. Using default 4:1.")
    except (ValueError, TypeError):
        st.error("Invalid ratio format. Must be numbers. Example: 4:1. Using default 4:1.")
    
    if input_hours is not None and anki_hours is not None:
        new_cards = calculate_new_cards(input_hours, anki_hours, total_cards, due_cards, input_part, anki_part)
        st.success(f"Ideal number of new cards: {new_cards}\n推奨新規カード枚数: {new_cards}")
        # Save the last used ratio
        with open("last_ratio.txt", "w") as f:
            f.write(ratio_input)
