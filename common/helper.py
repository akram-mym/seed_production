
def calculate_age(birth_year, current_year):
    return current_year - birth_year



def landmeasurement_to_sqm(l1,l2,w1,w2):
    total_sqm = ((l1 + l2) / 2) * ((w1 + w2 ) / 2)
    total_deci = total_sqm / 40.4864
    return total_deci