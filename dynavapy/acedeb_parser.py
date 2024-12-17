import argparse
import os

def parseAceDebFile(f):
    lines = f.readlines()
    f.close()

    # remove newline
    lines = [line.rstrip() for line in lines]
    return lines

def getAllRows(d):
    lines = []
    for file in os.listdir(d):
        if not file.startswith('.'):
            p = os.path.join(d, file)
            with open(p, 'r') as f:
                lines.extend(parseAceDebFile(f))

    return lines


def getRowKey(row, index):
    # A-NR + 
    aNr = row[29:49]
    dateTime = row[119:133]

    return aNr + "|" + dateTime + "|" + str(index)



if __name__ == '__main__':
    print("Current working directory:", os.getcwd())

    parser = argparse.ArgumentParser()
    parser.add_argument('-s', "--AceDebDirSource", help="Path to source files")
    parser.add_argument('-t', "--AceDebDirTest", help="Path to test files")
    args = parser.parse_args()
    
    if args.AceDebDirSource and args.AceDebDirTest:

        # read all source rows
        sourceDir = os.path.join(os.getcwd(), args.AceDebDirSource)
        sourceLines = getAllRows(sourceDir)

        # read all test rows
        testDir = os.path.join(os.getcwd(), args.AceDebDirTest)
        testLines = getAllRows(testDir)

        slines = len(sourceLines)
        tlines = len(testLines)


        sourceDict = {}
        for l in sourceLines:
            ind = getRowKey(l, 0)
            if ind in sourceDict:
                ind = getRowKey(l, 1)
                if ind in sourceDict:
                    print("Not unique id in sourceDict!")
                    exit(-1)
            sourceDict[ind] = l

        extraDict = {}
        testDict = {}
        for l in testLines:
            ind = getRowKey(l, 0)
            if ind in testDict:
                ind = getRowKey(l, 1)
                if ind in testDict:
                    print("Not unique id in testDict")
                    exit(-1)
            testDict[ind] = l
            extraDict[ind] = l

        # start verification

        diffs = []
        extras = []
        corrects = 0
        missing = []

        for key in sourceDict:
            s = sourceDict[key]
            if key in testDict:
                t = testDict[key]
                if s[3:] != t[3:]:
                    d = {}
                    d['Source'] = s
                    d['Test'] = t
                    d['SourceLen'] = len(s)
                    d['TestLen'] = len(t)
                    d['ErrPos'] = []
                    if len(s) == len(t):
                        map = ''
                        errPos = []
                        for i in range(len(s)):
                            if s[i] != t[i]:
                                map = map + 'X'
                                errPos.append(i)
                            else:
                                map = map + ' '
                        d['Map'] = map
                        d['ErrPos'] = errPos

                    diffs.append(d)
                else:
                    corrects = corrects + 1

                del testDict[key]
                del extraDict[key]
            else:
                missing.append(key)
        
        # present results
        print("======================================================================================================")
        print("Test summary:")
        print(f'Total source rows:\t {slines:10}')
        print(f'Total test rows:\t {tlines:10}')
        print(f'Correct lines: \t\t {corrects:10}')
        if len(missing) > 0:
            print(f'Missing lines:\t\t {len(missing):10}')

        if len(extraDict) > 0:
            print(f'Extra lines:\t\t {len(extraDict):10}')

        if len(diffs) > 0:
            print(f'Difference lines:\t {len(diffs):10}')
            errPos = {}
            for d in diffs:
                for e in d['ErrPos']:
                    if e not in errPos:
                        errPos[e] = 1
                    else:
                        errPos[e] = errPos[e] + 1

            print("Error positions:")
            for key in errPos:
                print(key,": " + str(errPos[key]))

            for d in diffs:
                print(d['Source'])
                print(" vs ")
                print(d['Test'])
                print("")
                print(d['Map'])
                print("")
                print("-------------------------------------------------------------------------------------------------------")

        if len(extraDict):
            print("Extra lines:")
            for l in extraDict:
                print(extraDict[l])
            

                    
        




        
        

        







                



