// ゲームの中で起きたことを、ゲームのページ（tools/web/index.html の gppEvent）へ知らせる。
// 受け取る所が無いページでは何もしない。
mergeInto(LibraryManager.library, {
    GppPageEvent: function (json) {
        if (typeof window.gppEvent === 'function') window.gppEvent(UTF8ToString(json));
    }
});
