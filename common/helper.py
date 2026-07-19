
def calculate_age(birth_year, current_year):
    return current_year - birth_year



def landmeasurement_to_sqm(l1,l2,w1,w2):
    total_sqm = ((l1 + l2) / 2) * ((w1 + w2 ) / 2)
    total_deci = total_sqm / 40.4864
    return total_deci

from datetime import date

def calculate_month_duration(r_date, p_date):
    """
    r_date = start date
    p_date = end date
    যদি আংশিক মাস থাকে তাহলে ১ মাস যোগ করবে
    """

    # মোট মাস (year + month)
    duration = (p_date.year - r_date.year) * 12 + (p_date.month - r_date.month)

    # যদি দিন (day) বেশি হয়, তাহলে আংশিক মাস → +1
    if p_date.day > r_date.day:
        duration += 1
        

    # negative হলে 0 ধরে নিই (safety)
    return max(duration, 0)
