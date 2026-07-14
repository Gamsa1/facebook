import requests

from odoo import models, fields


class CrmFacebookPage(models.Model):
    _name = 'crm.facebook.page'
    _description = 'Facebook Page'

    name = fields.Char(required=True)
    access_token = fields.Char(required=True, string='Page Access Token')
    form_ids = fields.One2many('crm.facebook.form', 'page_id', string='Lead Forms')

    webhook_url = fields.Char(
        compute='_compute_webhook_info', string='Webhook Callback URL',
        help="Paste this into Meta -> Webhooks -> Callback URL.")
    webhook_verify_token = fields.Char(
        compute='_compute_webhook_info', string='Webhook Verify Token',
        help="Paste this into Meta -> Webhooks -> Verify Token. "
             "Change it in Settings > Technical > System Parameters "
             "(facebook.webhook.verify_token).")

    def _compute_webhook_info(self):
        icp = self.env['ir.config_parameter'].sudo()
        base_url = icp.get_param('web.base.url') or ''
        token = icp.get_param('facebook.webhook.verify_token') or ''
        for rec in self:
            rec.webhook_url = '%s/facebook/leadgen/webhook' % base_url
            rec.webhook_verify_token = token

    def form_processing(self, response):
        if not response.get('data'):
            return
        for form in response['data']:
            if self.form_ids.filtered(lambda f: f.id_facebook_form == form['id']):
                continue
            self.form_ids.create({
                'name': form['name'],
                'id_facebook_form': form['id'],
                'page_id': self.id}).get_fields()

        if response.get('paging', {}).get('next'):
            self.form_processing(requests.get(response['paging']['next']).json())

    def get_forms(self):
        fb_api = self.env['ir.config_parameter'].get_param('facebook.api.url')
        response = requests.get(
            fb_api + self.name + "/leadgen_forms",
            params={'access_token': self.access_token}).json()
        self.form_processing(response)
