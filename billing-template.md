{#- vim: set ft=htmldjango: -#}
{# -*- coding: utf-8 -*- #}

# {{name}} 

Ahoj,

celková cena je {{"%.2f"|format(total.totalPrice)}} Kč,
celková váha čajů {{total.weight}} g.

| Číslo | Popis | Množství | Ceník | Čaj [Kč] | Balení | Balné [Kč] | Celkem [Kč] |
|:---- |:---- | ----:| ---- | ----:| ----:| ----:| ----:|
{% for o in orders %}| {{o.item}} | {{o.priceEntry.description}} | {% if o.unit == "vzorek" %}vzorek{% elif o.quantity == 0 %}vynechano{% else %}{{o.quantity}} {{o.unit}}{% endif %} | {% if o.wholesale %}VO{% else %}MO{% endif %} | {{"%.2f"|format(o.sellTotal.sellPrice)}} | {{o.nicePackages}} | {{o.nicePackingPrice}} | {{"%.2f"|format(o.sellTotal.totalPrice)}} |
{% endfor %}

<div class="page-break" />
<!-- ------------------------------------------------------------------------------- -->


