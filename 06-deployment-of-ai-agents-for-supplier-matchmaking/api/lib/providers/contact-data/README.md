# Contact data providers

Contact research asks a prospecting tool for companies, people and emails. Any tool plugs in by implementing this interface:

```js
module.exports.create = (env) => ({
  kind: 'live',          // 'live' | 'mock'
  connected: true,       // false until credentials exist; the UI then says "not connected"
  async balance(),                                   // credits left (number)
  async company(domain),                             // { name, city, founded, website, industry, size, related_domains, people_listed }
  async people(domain, { page, positions }),         // { items: [{ first_name, last_name, position, profile_url, ref }], total }
  async email(person)                                // { email, status }
});
```

Select with `CONTACT_PROVIDER` (default `mock`):

| Value | File | State |
|---|---|---|
| `mock` | `mock.js` | working, fake data, free |
| `example` | `example.js` | template for a generic REST API, copy and edit |
| `snovio` | `snovio.js` | working adapter (the tool used in the original build) |
| `apollo` | `apollo.js` | stub, to implement |
| `zoominfo` | `zoominfo.js` | stub, to implement |
| `clay` | `clay.js` | stub, to implement |

To add a tool: copy `example.js`, fill in the three calls, register it in `index.js`.
