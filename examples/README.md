# Why do two orders share a cart?

1. In Browser Lite or the desktop app, turn on **Code** and attach [cart.py](cart.py) and [checkout.py](checkout.py) together.
2. Enter `/find add_item`. You'll see the definition, import and call across both files.
3. Enter `/lint`. On line 4 of `cart.py`, the empty list is created once, when Python defines the function. Each call that omits the cart reuses that same list.

Both commands work locally without calling a language model or running the attached code. If you have Ollama and a chat model installed, ask *Why would two new orders share items? Suggest a regression test.*

## A possible fix

```python
def add_item(item, cart=None):
    if cart is None:
        cart = []
    cart.append(item)
    return cart
```

Try two calls to `new_order()`. With this change each should return its own list containing only `"tea"`. The example files intentionally keep the bug so you can reproduce the demo.
