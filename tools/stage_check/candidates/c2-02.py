# 形 輪。上を右へ跳び、下の低い通路を左へ戻り、左の塔を登って同じ踏み切りへ帰る。カメラが追う広い面。
# 気づく 宙の > は穴の上にあり、跳んで通るたびに切り替わる。立ったままでは触れないので、その場で踏み直せない。
#        1回目に通ると傾き、傾いたままでは右下のゴールの前のトゲを跳べない（低い天井の下で、右への跳びが0.4マスになる）。
# 選ぶ 傾いたまま右下で粘るか、下の通路を左へ戻るか。2周目はどこから踏み切るか（ふちぎりぎりだと > の上を越えて、傾いたまま着く）。
# やる 段のふちから跳んで > に触れ、流されて右へ着く。下の通路のトゲ2つを低く左へ跳び、縦穴で右へ跳んで塔の面に着いて登る。
#      塔からゆっくり降り、段のまん中から跳んでもう一度 > に触れる。傾きが戻って手前に落ちるので、屋根の下のトゲをふつうに跳んでゴールへ。
# 素直な手 傾いたまま屋根の下のトゲへ跳ぶと、ほとんど進まずに落ちる。塔から走って降りると、流されて穴に落ちる。
#          1回目に段の奥から跳ぶと、> に触れても穴を越えられない。
# トゲ 上の穴の底がそのまま下の通路の天井になる（傾けずに下の通路で跳ぶと当たる）。下の通路の床に2マスが2つ。屋根の下に2マス。上の棚の左の端。
# 星 上の棚の左の端 (17, 10)。右の壁を登って棚へ跳び移り、棚の端のトゲの手前まで歩いて取り、同じ道を戻る。本筋では右の壁も棚も使わない。
#
# 同じ > に2回触れる面。stagekit.order は切ったぶんを打ち消して数えるので、順の欄は空になる。触れた回数は下の twice で見る。
# 塔（4マス）は、傾ける前に左の縦穴へ降りられないようにする仕切り。外しても解けるが、縦穴に降りると出られなくなる（下の bypass）。
# 左上のかたまりは塔の上の天井。無いと塔の上から跳んで > まで届き、段の上で踏み切りを選ぶ所が要らなくなる。
# > に触れずに穴を渡れる跳びは無い（ふつうの跳びは 6.3 マス。穴は6マスだが、ふちの近くから跳ぶと必ず > の当たりを通る）。
t = '''
#############################
########                    #
########         *          #
#               X########   #
#                           #
#  ###                      #
#  ###         >            #
#  ###                      #
#  ###  S                   #
#  #########XXXXXX     ######
#                           #
#                          G#
########XX###XX##########XX##
'''.strip('\n')
stage('c2-02', t, '', obstacles='>', wide=True)
firm('c2-02')
# 帰り道（下の通路）をふさぐと解けない。2回目に > を通らないと終われない
stagekit.replaced('c2-02', MAPS['c2-02'], {'corridor closed': [(5, 1, '#'), (5, 2, '#')],
                                           'shaft closed': [(1, 3, '#'), (2, 3, '#')]})


def twice(name, text):
    """解く手順で > に触れた回数と、そのたびの入・切を出す。入れて、切って、ちょうど2回であること"""
    sol = search.plain(text) or search.search(text)[0]
    p = search.settle(P(World(text)))
    seq = []
    for act in sol:
        p = search.apply(p, act)
        seq += ['on' if e[3] else 'off' for e in p.log if e[0] == 'switch']
    ok = seq == ['on', 'off']
    print('    %-58s > %s  %s' % (name + ': same switch twice', ' '.join(seq), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def tilted_goal(name, text):
    """傾いたままゴールに触れる手が1つも無いこと（たどり着ける全部の状態から1手ずつ見る）"""
    bad = [q for (p, a, q) in search.explore(text) if q is not None and q.won and q.sec[0] != 0]
    ok = not bad
    print('    %-58s %s  %s' % (name + ': goal only when level', 'none tilted' if ok else 'tilted goal at (%.1f,%.1f)' % bad[0].pos, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def bypass(name, text):
    """> に1度も触れずにゴールする手が無いこと（たどり着ける全部の状態から1手ずつ見る）。
    傾いていないまま左の縦穴（x が3より左）に立つ状態が無いこと。塔を外すと、その状態ができること。
    下の通路は傾けないと抜けられない（天井のトゲに当たる）ので、傾ける前に縦穴へ降りるとやり直しになる。塔はそれを止めている"""
    def scan(t):
        free = level = False
        for (p, a, q) in search.explore(t):
            if q is None:
                continue
            free |= q.won and not q.on
            level |= not q.won and q.sec[0] == 0 and q.pos[0] < 3
        return free, level
    g = [list(r) for r in text.split(chr(10))]
    for r in range(5, 9):
        for c in range(3, 6):
            g[r][c] = ' '
    free, level = scan(text)
    _, opened = scan(chr(10).join(''.join(r) for r in g))
    ok = not free and not level and opened
    print('    %-58s %s, %s, %s  %s' % (name + ': bypass', 'GOAL WITHOUT > NG' if free else 'no goal without >',
                                         'LEVEL IN THE SHAFT NG' if level else 'never level in the shaft',
                                         'no tower: level in the shaft' if opened else 'no tower: still never NG', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


twice('c2-02', MAPS['c2-02'])
tilted_goal('c2-02', MAPS['c2-02'])
bypass('c2-02', MAPS['c2-02'])
