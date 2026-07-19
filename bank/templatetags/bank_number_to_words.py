from django import template

register = template.Library()


ONES = (
    "", "One", "Two", "Three", "Four", "Five",
    "Six", "Seven", "Eight", "Nine"
)

TEENS = (
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen",
    "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"
)

TENS = (
    "", "", "Twenty", "Thirty", "Forty",
    "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"
)


def two_digit_words(n):
    if n < 10:
        return ONES[n]

    elif n < 20:
        return TEENS[n - 10]

    else:
        tens = n // 10
        ones = n % 10

        if ones:
            return f"{TENS[tens]} {ONES[ones]}"
        return TENS[tens]


def three_digit_words(n):
    hundred = n // 100
    remainder = n % 100

    words = ""

    if hundred:
        words += f"{ONES[hundred]} Hundred"

    if remainder:
        if words:
            words += " "
        words += two_digit_words(remainder)

    return words


def number_to_words(n):
    if n == 0:
        return "Zero"

    crore = n // 10000000
    n %= 10000000

    lakh = n // 100000
    n %= 100000

    thousand = n // 1000
    n %= 1000

    hundred = n

    words = []

    if crore:
        words.append(f"{three_digit_words(crore)} Crore")

    if lakh:
        words.append(f"{three_digit_words(lakh)} Lakh")

    if thousand:
        words.append(f"{three_digit_words(thousand)} Thousand")

    if hundred:
        words.append(three_digit_words(hundred))

    return " ".join(words)


@register.filter
def currency_to_words(value):
    """
    Convert number to currency words.
    Example:
    1250 -> One Thousand Two Hundred Fifty Taka Only
    """

    try:
        value = float(value)
    except (ValueError, TypeError):
        return value

    taka = int(value)
    paisa = int(round((value - taka) * 100))

    words = number_to_words(taka)

    result = f"{words} Taka"

    if paisa > 0:
        result += f" And {number_to_words(paisa)} Paisa"

    result += " Only"

    return result