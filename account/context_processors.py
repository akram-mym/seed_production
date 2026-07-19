def company_byear(request):
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            # print(profile)
            return {
                'current_company': profile.com_id.cname,
                'current_byear': profile.byear
            }
        except:
            pass

    return {
        'current_company': None,
        'current_byear': None,
        
    }