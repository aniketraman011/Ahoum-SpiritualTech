from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    scope = "auth"


class BookingRateThrottle(UserRateThrottle):
    scope = "booking"


class PaymentRateThrottle(UserRateThrottle):
    scope = "payment"


class UploadRateThrottle(UserRateThrottle):
    scope = "upload"


class WebhookRateThrottle(AnonRateThrottle):
    scope = "webhook"
