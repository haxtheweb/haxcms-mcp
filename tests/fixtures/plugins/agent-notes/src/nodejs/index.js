export default {
  operations: {
    async notesList(ctx, req) {
      return { status: 200, body: { q: req.query.q || "", notes: ["one"] } };
    },
    async notesChange(ctx, req) {
      if (!req.body.text) return { status: 422, body: { error: "Write some text" } };
      return { status: 200, body: { id: req.params.id, text: req.body.text } };
    },
    async notesDelete() {
      return { status: 200, body: { deleted: true } };
    },
  },
};
