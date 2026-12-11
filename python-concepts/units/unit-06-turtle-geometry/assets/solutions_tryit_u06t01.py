side = 60
gap = 40

import turtle

# Lift the pen and move forward gap steps.
turtle.penup()
turtle.forward(gap)

# Lower the pen, then draw a square with sides of length side.
turtle.pendown()
for corner in range(4):
    turtle.forward(side)
    turtle.left(90)

turtle.done()
