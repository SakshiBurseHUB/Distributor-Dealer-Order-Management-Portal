# Design Guide

## 1. Design Goals

- Clean, professional and easy to use
- Same look on every page
- Works on desktop, tablet and mobile

## 2. Colour Theme

| Colour | Code | Use |
|---|---|---|
| Navy | `#0B1F3A` | Sidebar, top bar and headings |
| Blue | `#1D4ED8` | Main buttons and links |
| Light blue | `#DBEAFE` | Highlights and selected rows |
| Page grey | `#F4F7FB` | Page background |
| White | `#FFFFFF` | Cards, forms and tables |
| Dark text | `#1F2937` | Normal text |
| Muted text | `#4B5563` | Help text |
| Border | `#D1D5DB` | Card and table borders |
| Green | `#15803D` | Success |
| Amber | `#B45309` | Warning and waiting |
| Red | `#B91C1C` | Error and rejection |

```css
:root {
  --navy: #0B1F3A;
  --primary: #1D4ED8;
  --light-blue: #DBEAFE;
  --page-bg: #F4F7FB;
  --card-bg: #FFFFFF;
  --text: #1F2937;
  --muted: #4B5563;
  --border: #D1D5DB;
  --success: #15803D;
  --warning: #B45309;
  --danger: #B91C1C;
}
```

## 3. Typography

- Font: Bootstrap 5 default system font
- Page title: 1.5rem, bold
- Section heading: 1.25rem
- Normal text: 1rem
- Table text: 0.875rem

## 4. Page Layout

```text
+-----------------------------------------------------+
| Top bar: Portal name     Notifications     Profile  |
+-------------+---------------------------------------+
|             | Page title             [Main button]  |
| Sidebar     | [Card]   [Card]   [Card]   [Card]     |
| menu        | Search and filters                    |
|             | Data table                            |
|             | Pagination                            |
+-------------+---------------------------------------+
```

- On small screens, the sidebar opens from a menu button.
- The login page has one centred card on a navy background and no sidebar.

## 5. Dashboards by Role

| Role | Main information |
|---|---|
| Super Admin | Users, roles and recent activity |
| Company Admin | Pending orders, sales, distributors and low stock |
| Sales Manager | Regional sales, distributor performance and targets |
| Distributor | Dealers, orders, stock and outstanding amount |
| Dealer | Recent orders, delivery status and available credit |
| Warehouse Manager | Orders to pack, dispatches and low stock |
| Finance Manager | Invoices, payments due and overdue amounts |

Each menu shows only the pages that the role can use.

## 6. Reusable Templates

```text
frontend/templates/
├── base.html
├── partials/
│   ├── navbar.html
│   ├── sidebar.html
│   ├── messages.html
│   └── pagination.html
└── accounts/
    └── login.html
```

Reusable parts: summary card, data table, status badge, form field and confirmation box.

## 7. Status Badge Colours

| Colour | Statuses |
|---|---|
| Grey | Draft, Cancelled |
| Amber | Pending Approval, On Hold, Partially Fulfilled |
| Blue | Order Placed, Approved, Stock Allocated, Picking & Packing, Dispatched, In Transit |
| Green | Delivered, Completed |
| Red | Rejected, Delivery Failed |

## 8. Forms and Tables

- Put a label above every field and mark required fields with `*`.
- Show each error message near its field.
- Ask for confirmation before cancel, reject or delete.
- Give long tables search, filters and pagination.
- Show a helpful message when a table is empty.
- Show dates as `DD-MM-YYYY`.
- Show money in Indian format, for example ₹1,00,000.00.

## 9. Accessibility

- Keep text easy to read against its background.
- Show status with text, not colour alone.
- Make buttons and forms usable with a keyboard.

## 10. Animation

| Animation | Where | Time |
|---|---|---|
| Slide up | Cards, sections and order list rows | 0.6s, once |
| Moving truck | Login page and dashboard | 6s, repeats |
| Truck drives to order stage | Orders page | 4s, repeats |
| Growing bars | Sales chart | 0.9s, once |
| Lift on hover | Cards | 0.2s |
| Move on hover | Menu items | 0.2s |
| Lift on hover | Buttons | 0.15s |
| Highlight on hover | Table rows | 0.2s |
| Blue glow on focus | Input fields | 0.2s |

Cards appear one after another with a small delay. Turn off motion when the user prefers reduced motion.

The class names use prefixes so that they do not clash with Bootstrap classes such as `.btn`, `.row` and `.nav`.

```css
@keyframes rise   { from { opacity: 0; transform: translateY(16px); } }
@keyframes grow   { from { transform: scaleY(0); } }
@keyframes drive  { from { left: 0; } to { left: calc(100% - 56px); } }
@keyframes arrive { from { left: 0; } }

.anim-rise   { animation: rise 0.6s ease-out backwards; }
.anim-bar    { transform-origin: bottom; animation: grow 0.9s ease-out backwards; }
.anim-truck  { animation: drive 6s ease-in-out infinite alternate; }
.anim-arrive { animation: arrive 4s ease-in-out infinite; }

.hover-lift { transition: transform 0.2s, box-shadow 0.2s; }
.hover-lift:hover { transform: translateY(-4px); box-shadow: 0 8px 20px rgba(11, 31, 58, 0.14); }
.hover-nav { transition: transform 0.2s, filter 0.2s; }
.hover-nav:hover { transform: translateX(4px); filter: brightness(1.3); }
.hover-btn { cursor: pointer; transition: transform 0.15s, filter 0.15s; }
.hover-btn:hover { transform: translateY(-2px); filter: brightness(1.15); }
.hover-row { transition: background 0.2s; }
.hover-row:hover { background: var(--light-blue); }
.focus-glow { transition: box-shadow 0.2s; }
.focus-glow:focus { box-shadow: 0 0 0 3px #93C5FD; }

@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}
```

## 11. Screens Designed

| Screen | Main parts |
|---|---|
| Login | Portal name, email, password, sign-in button and truck route |
| Company Admin dashboard | Side menu, summary cards, order journey, sales chart and recent orders |
| Orders | Order tracking, search, status filter and order table |
| Products | Product cards with price, minimum order quantity and stock status |

Design preview: https://claude.ai/artifact/7Q1xUX8z7SvDraZKM8yopD

Names and numbers in the preview are sample data.
