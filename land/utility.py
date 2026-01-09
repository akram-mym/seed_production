

from asyncio.log import logger


def clean_phone_number(phone_number):
    """
    Clean and format phone number
    """
    if not phone_number:
        return ""
    
    # Remove all non-numeric characters except plus sign
    cleaned = ''.join(c for c in str(phone_number) if c.isdigit() or c == '+')
    
    # Remove leading zeros if present after country code
    if cleaned.startswith('+'):
        parts = cleaned.split('+')
        if len(parts) > 1:
            country_code = parts[0]
            number = parts[1].lstrip('0')
            cleaned = f"+{country_code}{number}"
    else:
        cleaned = cleaned.lstrip('0')
    
    return cleaned


def log_message_sent(landlord, user, message_type, message_content, status='sent', error=None):
    """
    Log message sending activity
    """
    from .models import MessageLog  # You need to create this model
    
    try:
        MessageLog.objects.create(
            landlord=landlord,
            user=user,
            message_type=message_type,
            message_content=message_content[:500],  # Limit length
            status=status,
            error_message=error[:200] if error else None,
            recipient_email=landlord.Email,
            recipient_phone=landlord.Mobile or landlord.Phone,
        )
        logger.info(f"Message logged: {message_type} to landlord {landlord.id}, status: {status}")
    except Exception as e:
        logger.error(f"Failed to log message: {str(e)}")