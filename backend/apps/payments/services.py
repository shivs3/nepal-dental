"""
Payment gateway service classes for NepalDental.

Supported gateways:
  - Khalti  (Nepal's leading digital wallet)
  - eSewa   (Nepal's popular payment service)
  - Stripe  (International cards)
"""
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

KHALTI_BASE_URL = 'https://khalti.com/api/v2'
ESEWA_PAYMENT_URL = 'https://esewa.com.np/epay/main'
ESEWA_VERIFY_URL = 'https://esewa.com.np/epay/transrec'


class KhaltiService:
    """Khalti digital wallet payment gateway."""

    def __init__(self):
        self.secret_key = getattr(settings, 'KHALTI_SECRET_KEY', '')
        self.public_key = getattr(settings, 'KHALTI_PUBLIC_KEY', '')
        self.headers = {
            'Authorization': f'Key {self.secret_key}',
            'Content-Type': 'application/json',
        }

    def initiate_payment(self, amount_npr: float, appointment, return_url: str = '') -> dict:
        """
        Initiate a Khalti payment and return the payment URL.

        :param amount_npr: Amount in NPR (will be converted to paisa internally)
        :param appointment: Appointment instance
        :param return_url: URL to redirect after payment
        :return: dict with {payment_url, pidx, transaction_id}
        """
        amount_paisa = int(amount_npr * 100)

        payload = {
            'return_url': return_url or getattr(settings, 'KHALTI_RETURN_URL', ''),
            'website_url': getattr(settings, 'SITE_URL', 'https://nepaldental.com'),
            'amount': amount_paisa,
            'purchase_order_id': str(appointment.id),
            'purchase_order_name': f'Dental Appointment - {appointment.booking_reference}',
            'customer_info': {
                'name': appointment.patient.full_name,
                'email': appointment.patient.email,
                'phone': appointment.patient.phone or '9800000000',
            },
        }

        try:
            response = requests.post(
                f'{KHALTI_BASE_URL}/epayment/initiate/',
                json=payload,
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            return {
                'success': True,
                'payment_url': data.get('payment_url', ''),
                'pidx': data.get('pidx', ''),
                'transaction_id': data.get('pidx', ''),
            }
        except requests.RequestException as exc:
            logger.error(f'Khalti initiate failed: {exc}')
            return {'success': False, 'error': str(exc)}

    def verify_payment(self, pidx: str) -> dict:
        """
        Verify a Khalti payment using the pidx.

        :param pidx: Payment index from Khalti callback
        :return: dict with verification status and transaction details
        """
        try:
            response = requests.post(
                f'{KHALTI_BASE_URL}/epayment/lookup/',
                json={'pidx': pidx},
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            status = data.get('status', '')
            return {
                'success': status == 'Completed',
                'status': status,
                'pidx': pidx,
                'transaction_id': data.get('transaction_id', ''),
                'amount': data.get('total_amount', 0) / 100,  # Convert paisa to NPR
                'raw': data,
            }
        except requests.RequestException as exc:
            logger.error(f'Khalti verify failed: {exc}')
            return {'success': False, 'error': str(exc)}


class EsewaService:
    """eSewa payment gateway for Nepal."""

    def __init__(self):
        self.merchant_code = getattr(settings, 'ESEWA_MERCHANT_CODE', 'EPAYTEST')
        self.success_url = getattr(settings, 'ESEWA_SUCCESS_URL', '')
        self.failure_url = getattr(settings, 'ESEWA_FAILURE_URL', '')

    def initiate_payment(self, amount_npr: float, appointment) -> dict:
        """
        Build eSewa payment form data.
        The frontend will POST this data to eSewa's payment URL.

        :param amount_npr: Amount in NPR
        :param appointment: Appointment instance
        :return: dict with form_action and form_data to POST to eSewa
        """
        transaction_uuid = str(appointment.id).replace('-', '')[:20]
        form_data = {
            'amt': str(amount_npr),
            'psc': '0',           # service charge
            'pdc': '0',           # delivery charge
            'txAmt': '0',         # tax amount
            'tAmt': str(amount_npr),
            'pid': transaction_uuid,
            'scd': self.merchant_code,
            'su': self.success_url,
            'fu': self.failure_url,
        }
        return {
            'success': True,
            'form_action': ESEWA_PAYMENT_URL,
            'form_data': form_data,
            'transaction_uuid': transaction_uuid,
        }

    def verify_payment(self, ref_id: str, amount: float, product_code: str) -> dict:
        """
        Verify an eSewa transaction via server-to-server call.

        :param ref_id: Reference ID from eSewa callback
        :param amount: Amount in NPR
        :param product_code: The pid used in initiation
        :return: dict with success status and raw response
        """
        params = {
            'amt': amount,
            'rid': ref_id,
            'pid': product_code,
            'scd': self.merchant_code,
        }
        try:
            response = requests.get(
                ESEWA_VERIFY_URL,
                params=params,
                timeout=30,
            )
            # eSewa returns XML: <response><status>SUCCESS</status></response>
            success = 'SUCCESS' in response.text
            return {
                'success': success,
                'raw': response.text,
                'ref_id': ref_id,
            }
        except requests.RequestException as exc:
            logger.error(f'eSewa verify failed: {exc}')
            return {'success': False, 'error': str(exc)}


class StripeService:
    """Stripe payment gateway for international cards."""

    def __init__(self):
        try:
            import stripe
            self._stripe = stripe
            stripe.api_key = getattr(settings, 'STRIPE_SECRET_KEY', '')
        except ImportError:
            self._stripe = None
            logger.warning('stripe package not installed. Run: pip install stripe')

    def create_payment_intent(self, amount_npr: float, currency: str = 'npr') -> dict:
        """
        Create a Stripe PaymentIntent.

        :param amount_npr: Amount in NPR (Stripe uses smallest currency unit: paisa)
        :param currency: Currency code (npr for Nepalese Rupee)
        :return: dict with client_secret and payment_intent_id
        """
        if not self._stripe:
            return {'success': False, 'error': 'Stripe not installed.'}

        amount_paisa = int(amount_npr * 100)
        try:
            intent = self._stripe.PaymentIntent.create(
                amount=amount_paisa,
                currency=currency,
                payment_method_types=['card'],
                metadata={'platform': 'nepaldental'},
            )
            return {
                'success': True,
                'client_secret': intent['client_secret'],
                'payment_intent_id': intent['id'],
            }
        except self._stripe.error.StripeError as exc:
            logger.error(f'Stripe PaymentIntent failed: {exc}')
            return {'success': False, 'error': str(exc)}

    def confirm_payment(self, payment_intent_id: str) -> dict:
        """
        Retrieve and check a Stripe PaymentIntent status.

        :param payment_intent_id: Stripe PaymentIntent ID
        :return: dict with success status and intent details
        """
        if not self._stripe:
            return {'success': False, 'error': 'Stripe not installed.'}

        try:
            intent = self._stripe.PaymentIntent.retrieve(payment_intent_id)
            succeeded = intent['status'] == 'succeeded'
            return {
                'success': succeeded,
                'status': intent['status'],
                'payment_intent_id': payment_intent_id,
                'amount': intent['amount'] / 100,
                'currency': intent['currency'],
                'raw': dict(intent),
            }
        except self._stripe.error.StripeError as exc:
            logger.error(f'Stripe confirm failed: {exc}')
            return {'success': False, 'error': str(exc)}

    def construct_webhook_event(self, payload: bytes, sig_header: str) -> object:
        """Verify and construct a Stripe webhook event."""
        if not self._stripe:
            return None
        webhook_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')
        try:
            event = self._stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
            return event
        except (ValueError, self._stripe.error.SignatureVerificationError) as exc:
            logger.error(f'Stripe webhook verification failed: {exc}')
            return None
