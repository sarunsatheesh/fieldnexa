"""Company-aware business documents using FieldNexa's existing colour palette."""
from io import BytesIO
from xml.sax.saxutils import escape
from decimal import Decimal, ROUND_HALF_UP


def render_document(row, company, kind):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, leftMargin=16*mm, rightMargin=16*mm,
                                 topMargin=16*mm, bottomMargin=19*mm)
    styles = getSampleStyleSheet()
    body = ParagraphStyle('BusinessBody', parent=styles['Normal'], fontSize=9, leading=13)
    title = ParagraphStyle('BusinessTitle', parent=styles['Heading1'], textColor=colors.HexColor('#ef2338'))
    def paragraph(value, style=body):
        return Paragraph(escape(str(value or '')).replace('\n', '<br/>'), style)
    def amount(value):
        if kind == 'Quotation':
            rounded = Decimal(str(value or 0)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
            return f'Rs {rounded:,}'
        return f'Rs {float(value or 0):,.2f}'

    issuer = company.get('company_name') or 'FieldNexa'
    identifier = row.get('estimation_no') or row.get('quote_id') or row.get('billing_id') or row.get('job_id')
    contact = '\n'.join(str(company[key]) for key in ('address', 'email', 'phone') if company.get(key))
    if company.get('gst_number'):
        contact += f"\nGSTIN: {company['gst_number']}"
    header = Table([[paragraph(issuer, title), paragraph(contact)]], colWidths=[100*mm, 78*mm])
    header.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                               ('LINEBELOW', (0, 0), (-1, -1), 1, colors.HexColor('#ef2338')),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 12)]))
    story = [header, Spacer(1, 7*mm), paragraph(kind, styles['Heading2']),
             paragraph(f"Reference: {identifier}\nDate: {row.get('quote_date') or row.get('complete_date') or ''}"),
             Spacer(1, 5*mm), paragraph('Prepared for', styles['Heading3']),
             paragraph('\n'.join(str(value) for value in (row.get('billing_name') or row.get('customer_name'),
                       row.get('address'), row.get('phone_number'), row.get('gstin') if kind != 'Quotation' else '') if value)), Spacer(1, 6*mm)]
    cells = [[paragraph(label) for label in ('#', 'Item / specification', 'Quantity', 'Unit price', 'Amount')]]
    inclusive_subtotal, inclusive_discount = Decimal(0), Decimal(0)
    for index, item in enumerate(row.get('items', []), 1):
        details = '\n'.join(str(value) for value in (item.get('name'), item.get('description'),
                    f"Model: {item['model']}" if item.get('model') else '',
                    f"Warranty: {item['warranty']}" if item.get('warranty') else '') if value)
        unit_price, line_amount = item.get('unit_price'), item.get('amount')
        if kind == 'Quotation':
            gross = Decimal(str(item['gross_amount'])) * (1 + Decimal(str(item.get('tax_percent', 0))) / 100)
            gross = gross.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
            inclusive_subtotal += gross.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
            inclusive_discount += gross - Decimal(str(item['amount']))
            unit_price = gross / Decimal(str(item['quantity']))
            line_amount = gross
        cells.append([paragraph(index), paragraph(details), paragraph(item.get('quantity')),
                      paragraph(amount(unit_price)), paragraph(amount(line_amount))])
    table = Table(cells, colWidths=[9*mm, 77*mm, 22*mm, 35*mm, 35*mm], repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fff0f2')),
        ('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#e2e8f0')), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 9), ('BOTTOMPADDING', (0, 0), (-1, -1), 9)]))
    story += [table, Spacer(1, 5*mm)]
    total = row.get('total', row.get('invoice_amount', 0))
    values = [('Subtotal', row.get('subtotal')),
              ('Discount', row.get('discount_amount')), ('Tax', row.get('tax_amount')),
              ('Rounding adjustment', row.get('round_off_amount')),
              ('AMC REPLACEMENT DISCOUNT', row.get('amc_product_discount')),
              ('Total', total), ('Collected', row.get('collected_amount'))]
    if kind == 'Quotation':
        discount = inclusive_discount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        rounded_total = Decimal(str(total)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        adjustment = rounded_total - (inclusive_subtotal - discount)
        values = [('Subtotal', inclusive_subtotal), ('Total discount', discount)]
        if adjustment:
            values.append(('Rounding adjustment', adjustment))
        values.append(('Total', rounded_total))
    if kind == 'Invoice':
        values.append(('Balance due', max(0, float(total or 0) - float(row.get('collected_amount') or 0))))
    totals = Table([[paragraph(label), paragraph(amount(value))] for label, value in values if value is not None],
                   colWidths=[135*mm, 43*mm])
    totals.setStyle(TableStyle([('LINEABOVE', (0, 0), (-1, 0), .5, colors.HexColor('#e2e8f0'))]))
    story.append(KeepTogether([totals, Spacer(1, 5*mm)]))
    if row.get('valid_until'):
        story.append(paragraph(f"Valid until: {row['valid_until']}"))
    for heading, key in [('Terms and conditions', 'terms'), ('Notes', 'notes')]:
        if row.get(key):
            story += [paragraph(heading, styles['Heading3']), paragraph(row[key]), Spacer(1, 4*mm)]
    story += [Spacer(1, 6*mm), paragraph(f"Prepared by: {row.get('prepared_by') or issuer}"),
              paragraph('Authorized signatory'), paragraph('Thank you for your business.')]
    def footer(canvas, doc):
        canvas.setFont('Helvetica', 8)
        canvas.drawString(16*mm, 10*mm, issuer)
        canvas.drawRightString(A4[0] - 16*mm, 10*mm, f'Page {doc.page}')
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
