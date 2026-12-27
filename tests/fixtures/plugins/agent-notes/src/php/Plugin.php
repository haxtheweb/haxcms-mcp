<?php
class AgentNotesPlugin {
  /** Implements operation notesList. */
  public function notesList($ctx, $req) {
    return ['status' => 200, 'body' => ['q' => $req['query']['q'] ?? '', 'notes' => ['one']]];
  }
  /** Implements operation notesChange. */
  public function notesChange($ctx, $req) {
    $text = $req['body']['text'] ?? '';
    if (!$text) { return ['status' => 422, 'body' => ['error' => 'Write some text']]; }
    return ['status' => 200, 'body' => ['id' => $req['params']['id'], 'text' => $text]];
  }
  /** Implements operation notesDelete. */
  public function notesDelete($ctx, $req) {
    return ['status' => 200, 'body' => ['deleted' => true]];
  }
}
