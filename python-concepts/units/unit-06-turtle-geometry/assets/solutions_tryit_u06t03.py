ink = "red"
thickness = 4
side = 60

import turtle

# turtle-check: open-path
# Set the ink and thickness, then draw three sides of a square.
turtle.pencolor(ink)
turtle.pensize(thickness)
turtle.forward(side)
turtle.left(90)
turtle.forward(side)
turtle.left(90)
turtle.forward(side)

turtle.done()
