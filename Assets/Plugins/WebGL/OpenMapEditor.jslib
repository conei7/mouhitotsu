// タイトルの「マップエディタ」から、ブラウザのマップエディタへ移る。
// 行き先はゲームのページ（tools/web/index.html の gppOpenEditor）が決める。
// そのページを使っていないときは、公開の URL のエディタへ移る。
mergeInto(LibraryManager.library, {
    GppOpenMapEditor: function () {
        if (typeof window.gppOpenEditor === 'function') {
            window.gppOpenEditor();
        } else {
            window.location.href = 'https://mouhitotsu.conei7-finance.workers.dev/editor/';
        }
    }
});
