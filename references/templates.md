# The 20 templates

Each design starts from something people in Bangladesh see every day, and that object does a job in the layout. Keep the object and its job together when you change a design.

| Id | Size | Use | Idea | Watch out |
|---|---|---|---|---|
| sale-01 | 1200x1200 | Discount, clothing | Woven gamcha with a stitched cloth label | The number is the design: 2 to 3 characters |
| sale-02 | 1200x628 | One price, short deadline | Price tag on a string; old price struck through in the text itself | Price up to 4 characters with ৳ |
| price-01 | 1200x1200 | Price list, daily rate | Ruled khata page on a wooden table, red pen circle on one price | The circle marks row 4. Move or remove `Pen circle`. Remove a row with its `Dots n` layer and two texts |
| menu-01 | 1080x1350 | Restaurant, set menu, iftar | Enamel plate seen from above | Picture slot is a circle: use a top-down food photo |
| package-01 | 1200x1200 | Internet or subscription plans | Column height shows the speed | Keep the heights in the order of the values. The orange column is the recommended one |
| product-01 | 1200x1200 | Honey, oil, spice | Honeycomb wall, wooden counter, price seal | For other products remove `Honeycomb` |
| product-02 | 1080x1350 | Beauty, premium product | Arch, leaves and plinth | English slot; headline is 3 short lines |
| food-01 | 1200x1200 | Tea stall, cafe, snacks | Striped awning and a glass of dudh cha | `Steam` belongs to a hot drink; remove it for cold ones |
| cover-01 | 1640x624 | Facebook cover | Rickshaw painting: flowers and scalloped hood | Text stays inside the panel |
| admission-01 | 1200x1200 | Admission, coaching | Graph paper with a protractor and compass arms | Three facts, each up to 11 characters |
| course-01 | 1200x628 | Live class, workshop | Ticket with a tear-off stub and a week strip | Dark day = class day. Swap the fill of `Day n` and its text colour |
| hiring-01 | 1200x1200 | Job post | An empty chair with a reserved card | Two or three job titles, one per line |
| quote-01 | 1080x1350 | Quote, greeting | Nakshi kantha running stitch | Two or three short lines. Credit a quote only to its real author |
| notice-01 | 1200x1200 | Closed, holiday, new hours | Shop shutter with a hanging sign | The yellow strip answers "when do you open again" |
| eid-01 | 1200x1200 | Eid, Ramadan | Jali screen with an arch open to the night sky | Longer greetings: use two lines and a smaller size |
| boishakh-01 | 1200x1200 | Pohela Boishakh, fair | Alpona ring | Bangla year: 14 April 2027 begins ১৪৩৪ |
| victory-01 | 1080x1350 | 16 December, 26 March | Red sun behind rising white planes | Keep it sober: no offers or prices on this one |
| thumb-01 | 1280x720 | YouTube, one speaker | Three stacked strips, person at right | Use the user's own cut-out photo |
| thumb-02 | 1280x720 | YouTube, comparison | Two halves and a VS seal | Two cut-outs of the same height |
| story-01 | 1080x1920 | Story, delivery area | Street map with a dotted route from shop to home | Change the area names; the map itself is imaginary |

## Drawing a new one in the same spirit

1. Find an object the customer already connects with the message: a shutter for "closed", a ticket for "seat", a khata for "prices".
2. Give that object a job. It holds the text, shows the amount or points at the price. If it could be deleted without loss, choose another.
3. Take the colours from the object, not from a trend. Two strong colours, one light, one dark.
4. One headline, one supporting line, one contact line. The key number or word takes 25 to 45% of the height or most of the width.
5. Draw in flat shapes with at most one soft shadow under the main object. No random blobs, sparkles or glow.
6. Write each text as `<text class="t" data-i="N" data-bw="MAX_WIDTH" data-bh="HEIGHT" transform="matrix(1 0 0 1 X Y)" ...><tspan x="0" y="0">...</tspan></text>` and give each group a `data-name`. Then `fill.py` and `render.py` work on it.
