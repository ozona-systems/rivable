# Setting up

| To | You need |
|---|---|
| read | to be signed in |
| send commands | that, and a phone key paired with the vehicle |

## 1. Sign in

```sh
rivable login
```

It asks for your Rivian email and password, then the code Rivian sends if you use two-factor. The password goes to Rivian and
isn't kept.

## 2. Add a phone key, and pair it

A command has to be signed by a key the vehicle knows. Pairing happens over Bluetooth, once, sitting in the vehicle with a
laptop:

```sh
pip install 'rivable[pair]'
rivable setup
```

Then on the vehicle's screen: **Settings › Drivers and Keys**, find **rivable**, and press **Set Up**.

After that the laptop isn't needed. Commands go through Rivian's cloud from anywhere, and the key can move to a server.
`rivable vehicles` says whether it's paired.

**Gen 2 R1 and R2.** Linux's own Bluetooth can't see them. Pair from a Mac or Windows laptop, or through Home Assistant with an
ESPHome Bluetooth proxy.

We haven't paired through `rivable setup` on a vehicle yet: our own key was paired by our app. The Bluetooth part is
rivian-python-client's, which is well used.

## Where it's kept

`~/.config/rivable/keys.json`, readable only by you: the session, and the key. Set another place with `--keys` or
`$RIVABLE_KEYS`. **Anyone with this file can unlock your vehicle.** Keep it out of backups you share, and out of git.

## Undoing it

```sh
rivable logout                  # removes the key from your account, and forgets the session
```

You can also remove **rivable** in the Rivian app, under Drivers and Keys. Do that if the file ever gets out.

## If something's wrong

| It says | Do |
|---|---|
| `the session has ended` | `rivable login`. Your key stays |
| `has no phone key yet` | `rivable setup` |
| Rivian won't add the key | an account holds a limited number: remove an old one in the Rivian app |
| `Not done: FORBIDDEN` or `failed` on everything | the key probably isn't paired: `rivable vehicles` |
| `Unknown: the vehicle never answered` | no signal where it's parked, most often. It may still do it |
| nothing heard on `status` | it's asleep, or doesn't send that reading |
