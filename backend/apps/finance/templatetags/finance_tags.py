from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    """Look up a value in a dictionary inside a template: {{ totals|get_item:label }}."""
    return mapping.get(key, 0)
