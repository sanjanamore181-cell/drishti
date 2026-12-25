from openpyxl import Workbook

wb = Workbook()
ws = wb.active
ws.append(["Ticket ID", "Customer Question", "Bot Answer", "Expected Answer", "Created At"])
ws.append([
    "TK-1001", "What is the refund status of order ORD-123?",
    "Your refund is completed.", "Refund is pending", "2026-12-24T10:00:00Z"
])
ws.append([
    "TK-1002", "Where is my order ORD-999?",
    "Your order is shipped and will arrive on 28 Dec.",
    "Shipped, ETA 28 Dec", "2026-12-24T10:05:00Z"
])
ws.append([
    "TK-1003", "Cancel my order ORD-555.",
    "I have escalated your cancellation request.",
    "Order cancelled", "2026-12-24T10:10:00Z"
])
wb.save("scripts/sample_import.xlsx")
print("wrote scripts/sample_import.xlsx")